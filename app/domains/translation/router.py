# app/domains/translation/router.py

from fastapi import APIRouter, File, UploadFile, Form, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import tempfile
import os
import shutil  # 💡 이 줄이 빠져서 발생한 에러입니다!
import cv2     # 영상 프레임 확인용 (없으면 추가)
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.domains.streaming import schema as streaming_schema
from app.domains.translation import schema as translation_schema
from app.domains.translation.service import TranslationService
from app.domains.user.model import User


router = APIRouter(prefix="/translations", tags=["Translation"])


@router.post(
    "/sign-to-text/video", 
    response_model=translation_schema.TextTranslationResponseDTO,
    summary="수어 영상(mp4) 파일 업로드를 통한 번역"
)
async def translate_sign_to_text(
    file: UploadFile = File(...),
    start_timestamp: int = Form(...),
    left_glove_id: Optional[str] = Form(None), 
    right_glove_id: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 영상 저장 (I/O 작업은 라우터에서 처리)
    save_dir = "app/storage/video_logs"
    os.makedirs(save_dir, exist_ok=True) 
    file_name = f"video_{start_timestamp}.mp4"
    video_path = os.path.join(save_dir, file_name)

    content = await file.read()
    with open(video_path, "wb") as f:
        f.write(content)

    try:
        print(f"\n[DEBUG] 🎬 영상 수신 완료 및 번역 시작 (TS: {start_timestamp})")

        # 2. 💡 복잡한 비즈니스 로직은 통째로 Service로 위임! (파일 경로만 넘겨줌)
        result_text = await TranslationService.process_uploaded_video(
            db=db,
            user_id=current_user.user_id,
            video_path=video_path,
            left_glove_id=left_glove_id,
            right_glove_id=right_glove_id,
            start_timestamp=start_timestamp
        )

        return translation_schema.TextTranslationResponseDTO(
            success=True, 
            text_content=result_text
        )

    except Exception as e:
        print(f"❌ 번역 파이프라인 에러: {e}")
        import traceback
        print("\n🚨 [CRITICAL] 번역 파이프라인 에러 상세 추적 로그:")
        traceback.print_exc() # 👈 이 한 줄이 터미널에 붉은색으로 범인의 위치를 정확히 찍어줍니다.

        return translation_schema.TextTranslationResponseDTO(
            success=False, 
            text_content="번역 중 오류가 발생했습니다."
        )

@router.post(
        "/text-to-sign",
        response_model=translation_schema.GeneratedSignDTO,
        summary="한국어 텍스트를 수어 아바타(Unity) 애니메이션으로 변환"
)
async def translate_text_to_sign(
        request_data: translation_schema.GenerateSignRequestDTO,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    의료진이 입력한 텍스트를 받아 AI 생성 모델을 거친 뒤,
    Unity 아바타가 재생할 수 있는 Sequence (Gloss) JSON 데이터를 반환합니다.
    """

    result_dto = await TranslationService.process_text_to_sign(
        db=db,
        user_id = current_user.user_id,
        request=request_data
    )

    return result_dto