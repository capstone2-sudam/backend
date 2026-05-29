# app/domains/glove/router.py

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db  # DB 세션 주입 함수 (프로젝트 설정에 맞게 확인)
from app.core.dependencies import get_current_user
from app.domains.glove import schema, service
from app.core.schemas import SuccessResponseDTO

router = APIRouter(prefix="/gloves", tags=["Glove Management"])

# POST /gloves : 신규 장갑 등록 (+postRegisterGlove)
@router.post("", response_model=SuccessResponseDTO)
async def post_register_glove(data: schema.GloveRequestDTO, db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    await service.GloveService.add_glove(
        db=db, 
        user_id=current_user.user_id,
        request=data
    )
    return SuccessResponseDTO(success=True, message="장갑 등록 완료")

# GET /gloves : 내 계정에 등록된 장갑 목록 조회 (+getGloveList)
@router.get("", response_model=list[schema.GloveResponseDTO])
async def get_glove_list(db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    return await service.GloveService.get_gloves_by_user(db=db, user_id=current_user.user_id)

# DELETE /gloves/{gloveId} : 특정 장갑 삭제 (+deleteGlove)
@router.delete("/{gloveId}", response_model=SuccessResponseDTO)
async def delete_glove(gloveId: str, db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    await service.GloveService.delete_glove(
        db=db, 
        glove_id=gloveId,
        user_id=current_user.user_id
        )
    return SuccessResponseDTO(success=True, message="장갑 삭제 완료")

# PUT /gloves/{gloveId}/status : 특정 장갑 상태 변경 (+putUpdateGloveStatus)
@router.put("/{gloveId}/status", response_model=SuccessResponseDTO)
async def put_update_glove_status(gloveId: str, data: schema.GloveStatusUpdateRequestDTO, db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    await service.GloveService.update_glove_status(
        db=db,
        glove_id=gloveId,
        user_id=current_user.user_id,
        request=data
    )
    return SuccessResponseDTO(success=True, message="장갑 업데이트 완료")