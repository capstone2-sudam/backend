# app/domains/translation/service.py

import os
import json
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from scipy.spatial.transform import Rotation as R

from app.domains.streaming import schema as streaming_schema
from app.domains.translation import schema as translation_schema
from app.domains.translation import model, repository

# 전처리 모듈 임포트

from app.domains.translation.preprocessing.extract_raw import extract_raw_features
from app.domains.translation.preprocessing.interpolation import interpolate_landmarks
from app.domains.translation.preprocessing.normalize import NormalizationProcessor
from app.domains.translation.preprocessing.time_sync import TimeSynchronizer
from app.domains.translation.clients.generation_client import GenerationClient
from app.domains.translation.clients.translation_client import TranslationClient
from app.domains.streaming.websocket_manager import glove_manager
from app.domains.glove.service import GloveService


def convert_sensor_payload_to_quat(glove_frames):
    converted = []

    for frame in glove_frames:
        frame = frame.copy()

        payload = frame.get("sensorPayload", [])

        if len(payload) != 13:
            converted.append(frame)
            continue

        flex = payload[:10]

        roll = payload[10]
        pitch = payload[11]
        yaw = payload[12]

        try:
            quat = R.from_euler(
                "xyz",
                [roll, pitch, yaw],
                degrees=True
            ).as_quat()

            qx, qy, qz, qw = quat

            if qw < 0:
                qx, qy, qz, qw = -qx, -qy, -qz, -qw

        except Exception:
            qx, qy, qz, qw = 0.0, 0.0, 0.0, 1.0

        frame["sensorPayload"] = (
            flex +
            [float(qx), float(qy), float(qz), float(qw)]
        )

        converted.append(frame)

    return converted

class TranslationService:

    # 💡 [새로 추가된 메서드] 라우터에서 넘겨받은 영상 파일의 전처리를 담당
    @staticmethod
    async def process_uploaded_video(
        db: AsyncSession,
        user_id: int,
        video_path: str,
        left_glove_id: Optional[str] = None,
        right_glove_id: Optional[str] = None,
        start_timestamp: int = 0
    ) -> str:
        
        left_id = left_glove_id if left_glove_id else None
        right_id = right_glove_id if right_glove_id else None

        # 2. 영상 프레임 추출 및 전처리 (비즈니스 로직)
        extracted_data = extract_raw_features(video_path)
        interpolated_data = interpolate_landmarks(extracted_data)
        normalized_data = NormalizationProcessor().normalize_sequence(interpolated_data)
        
        # 2. 타임스탬프 절대 시간으로 변환
        # 전처리 모듈이 뽑아준 프레임별 상대 시간(ms)에 실제 촬영 시작 시간(ms)을 더해줍니다.
        for frame in normalized_data:
            # 기존 frame['timestamp']는 영상 시작점으로부터의 상대 시간(예: 33ms, 66ms)
            frame['timestamp'] = start_timestamp + frame['timestamp']

        # 3. VideoPackageRequestDTO 스펙에 맞게 포장
        request_data = streaming_schema.VideoPackageRequestDTO(
            metadata={"totalFrames": len(normalized_data), "fps": 30},
            frames=normalized_data
        )

        # 4. 🚀 다중 기기 통합 파이프라인 호출
        return await TranslationService.process_video_to_text(
            db=db,
            user_id=user_id,
            request=request_data,
            left_glove_id=left_id,
            right_glove_id=right_id
        )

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

        normalized_video_frames = [frame.model_dump(by_alias=False) for frame in request.frames]

        # 가공되지 않은 미디어파이프 원본 비디오 트래킹 데이터 백업
        video_save_dir = os.path.join("app", "storage", "streaming", "normalized", str(user_id), today_str)
        os.makedirs(video_save_dir, exist_ok=True)
        video_file_name = f"normalized_user{user_id}_{time_str}_{short_uuid}.json"
        video_file_path = os.path.join(video_save_dir, video_file_name)

        try:
            with open(video_file_path, "w", encoding="utf-8") as f:
                json.dump(normalized_video_frames, f, ensure_ascii=False)
        except Exception as e: 
            print(f"[Storage Error] Normalized 비디오 트래킹 백업 실패: {e}")
        
        left_glove_buffer = glove_manager.get_and_flush_buffer(left_glove_id) if left_glove_id else []
        right_glove_buffer = glove_manager.get_and_flush_buffer(right_glove_id) if right_glove_id else []

        left_glove_buffer = convert_sensor_payload_to_quat(left_glove_buffer)
        right_glove_buffer = convert_sensor_payload_to_quat(right_glove_buffer)


        # 4. 시간 동기화 (영상과 장갑 데이터 Align)
        aligned_dict_list = TimeSynchronizer.align_dual(
            video_frames=normalized_video_frames,
            left_glove_frames=left_glove_buffer,
            right_glove_frames=right_glove_buffer,
            max_time_diff_ms=150
        )

        # 5. DTO 변환 및 AI 모델 서버로 전송
        streaming_dtos = [streaming_schema.AlignedSignDTO.model_validate(data) for data in aligned_dict_list]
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