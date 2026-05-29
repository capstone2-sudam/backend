# app/domains/translation/service.py

import os
import json
import uuid
from datetime import datetime
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.streaming import schema as streaming_schema
from app.domains.translation import schema as translation_schema
from app.domains.translation import model, repository

# 전처리 모듈 임포트
from app.domains.translation.preprocessing.interpolation import interpolate_landmarks
from app.domains.translation.preprocessing.normalize import NormalizationProcessor
from app.domains.translation.preprocessing.time_sync import TimeSynchronizer
from app.domains.translation.clients.generation_client import GenerationClient
from app.domains.translation.clients.translation_client import TranslationClient
from app.domains.streaming.websocket_manager import glove_manager

class TranslationService:

    # [수어 영상 -> 한국어 텍스트] 다중 기기 통합 파이프라인
    @staticmethod
    async def process_video_to_text(
        db: AsyncSession, 
        user_id: int, 
        request: streaming_schema.VideoPackageRequestDTO,
        left_glove_id: str, # glove_id를 받아 스트리밍 버퍼에서 조회하도록
        right_glove_id: str
    ) -> str:

        now = datetime.now()
        today_str = now.strftime("%Y%m%d")
        time_str = now.strftime("%H%M%S")
        short_uuid = uuid.uuid4().hex[:4]

        raw_video_frames = [frame.model_dump(by_alias=False) for frame in request.frames]

        # 가공되지 않은 미디어파이프 원본 비디오 트래킹 데이터 백업
        video_save_dir = os.path.join("app", "storage", "streaming", "raw_video", str(user_id), today_str)
        os.makedirs(video_save_dir, exist_ok=True)
        video_file_name = f"raw_video_user{user_id}_{time_str}_{short_uuid}.json"
        video_file_path = os.path.join(video_save_dir, video_file_name)

        try:
            with open(video_file_path, "w", encoding="utf-8") as f:
                json.dump(raw_video_frames, f, ensure_ascii=False)
        except Exception as e: 
            print(f"[Storage Error] Raw 비디오 트래킹 백업 실패: {e}")

        # 2. 영상 전처리 파이프라인
        # Step A: 결측치 보간
        interpolated_video = interpolate_landmarks(raw_video_frames)
        
        # Step B: 어깨 기준 정규화 (상태 유지를 위해 인스턴스 생성)
        normalizer = NormalizationProcessor()
        normalized_video = normalizer.normalize_sequence(interpolated_video)
        
        # 3. 장갑 데이터 가져오기 (임시 모킹)
        left_glove_buffer = glove_manager.get_and_flush_buffer(left_glove_id)
        right_glove_buffer = glove_manager.get_and_flush_buffer(right_glove_id)

        # 4. 시간 동기화 (영상과 장갑 데이터 Align)
        aligned_dict_list = TimeSynchronizer.align_dual(
            video_frames=normalized_video,
            left_glove_frames=left_glove_buffer,
            right_glove_frames=right_glove_buffer,
            max_time_diff_ms=150
        )

        # 5. DTO 변환 및 AI 모델 서버로 전송
        streaming_dtos = [streaming_schema.AlignedSignDTO(**data) for data in aligned_dict_list]         
        translation_dtos = [
            translation_schema.AlignedSignDTO.from_streaming_dto(dto) 
            for dto in streaming_dtos
        ]
        
        # 번역에 사용된 평탄화 데이터를 JSON 파일로 로컬 저장
        # 저장할 디렉토리 경로 생성
        log_save_dir = os.path.join("app", "storage", "translation_logs", str(user_id), today_str)
        os.makedirs(log_save_dir, exist_ok=True)
        log_file_name = f"sign_data_user{user_id}_{time_str}_{short_uuid}.json"
        log_file_path = os.path.join(log_save_dir, log_file_name)
        
        # 데이터를 Dict로 변환 후 JSON 파일 쓰기
        dump_data = [dto.model_dump(by_alias=False) for dto in translation_dtos]
        with open(log_file_path, "w", encoding="utf-8") as f:
            json.dump(dump_data, f, ensure_ascii=False)

        # AI 원격 추론 서버 통신
        translated_text = await TranslationClient.predict_text(translation_dtos)

        # 🌟 (수정된 코드) None을 방어하여 깔끔한 텍스트로 결합
        # 예: 왼손만 있으면 "GL0001L", 양손 다 있으면 "GL0001L,GL0001R"
        used_gloves = []
        if left_glove_id and len(left_glove_buffer) > 0:
            used_gloves.append(left_glove_id)
        if right_glove_id and len(right_glove_buffer) > 0:
            used_gloves.append(right_glove_id)

        # 실제 사용된 장갑이 있으면 콤마로 묶고, 아예 없으면 None(DB에 NULL로 들어감) 처리
        combined_glove_ids = ",".join(used_gloves) if used_gloves else None
        
        # 6. 번역 로그 DB 저장
        log_entry = model.TranslationLog(
            user_id=user_id,
            glove_id=combined_glove_ids,
            direction="SIGN_TO_TEXT",
            sign_file_path=log_file_path,
            text_content=translated_text,
            avatar_file_path=None,
            status="SUCCESS"
        )
        await repository.TranslationLogRepository.save(db, log_entry)

        # 🚨 번역된 텍스트만 깔끔하게 반환
        return translated_text
    
    # [한국어 텍스트 -> 수어 아바타(Gloss)] 파이프라인
    @staticmethod
    async def process_text_to_sign(
        db: AsyncSession,
        user_id: int,
        request: translation_schema.GenerateSignRequestDTO
    ) -> translation_schema.GeneratedSignDTO:
        avatar_data = await GenerationClient.generate_sign(request.input_text)

        now = datetime.now()
        today_str = now.strftime("%Y%m%d")
        time_str = now.strftime("%H%M%S")
        short_uuid = uuid.uuid4().hex[:4]
        
        save_dir = os.path.join("app", "storage", "avatar_logs", str(user_id), today_str)
        os.makedirs(save_dir, exist_ok=True)
        
        file_name = f"avatar_user{user_id}_{time_str}_{short_uuid}.json"
        file_path = os.path.join(save_dir, file_name)
        
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(avatar_data, f, ensure_ascii=False)
        except Exception as e:
            print(f"[Storage Error] 아바타 JSON 백업 실패: {e}")

        # 3. DB에 번역 로그 저장
        log_entry = model.TranslationLog(
            user_id=user_id,
            glove_id=None, # 텍스트->수어 모드이므로 물리 장갑을 사용하지 않음
            direction="TEXT_TO_SIGN",
            sign_file_path=None,
            text_content=request.input_text, # 의사가 입력한 한국어 원문
            avatar_file_path=file_path,      # Unity 재생용 JSON 경로
            status="SUCCESS"
        )
        await repository.TranslationLogRepository.save(db, log_entry)

        # 4. JSON 딕셔너리를 Flutter로 반환하기 위해 Pydantic DTO로 변환
        return translation_schema.GeneratedSignDTO(**avatar_data)