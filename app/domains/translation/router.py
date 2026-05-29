# app/domains/translation/router.py

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.domains.streaming import schema as streaming_schema
from app.domains.translation import schema as translation_schema
from app.domains.translation.service import TranslationService
from app.domains.user.model import User
from app.domains.glove.service import GloveService

router = APIRouter(prefix="/translations", tags=["Translation"])

# 태블릿에서 수집된 비디오 프레임 배열(Chunk)을 받아 보간, 정규화, 장갑 센서와의 시간 동기화를 거쳐 AI 모델로 번역 수행
@router.post(
    "/sign-to-text", 
    response_model=translation_schema.TextTranslationResponseDTO,
    summary="수어 영상을 텍스트로 번역 (Chunking)"
)
async def translate_sign_to_text(
    request_data: streaming_schema.VideoPackageRequestDTO,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    
    active_glove = await GloveService.get_gloves_by_user(db=db, user_id=current_user.user_id)
    left_id = None
    right_id = None

    for glove in active_glove:
        if glove.direction == 'L':
            left_id = glove.glove_id
        elif glove.direction == 'R':
            right_id = glove.glove_id
    
    result_text = await TranslationService.process_video_to_text(
        db=db,
        user_id=current_user.user_id, 
        request=request_data,
        left_glove_id=left_id,
        right_glove_id=right_id
    )

    return translation_schema.TextTranslationResponseDTO(
        success=True, 
        text_content=result_text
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