# app/domains/glove/schema.py

from pydantic import Field
from typing import Optional
from app.core.schemas import CamelModel

# 1. 장갑 등록 요청 DTO
class GloveRequestDTO(CamelModel):
    device_id: str = Field(..., alias="deviceId")
    nickname: Optional[str] = Field(None, description="장갑 별명 (예: 내 왼손 장갑)")

# 2. 장갑 정보 응답 DTO
class GloveResponseDTO(CamelModel):
    glove_id: str = Field(..., alias="gloveId")
    user_id: int = Field(..., alias="userId")
    direction: str
    nickname: Optional[str] = None
    status: str

    class Config:
        from_attributes = True # 기존 orm_mode = True 호환
    
# 3. 장갑 상태 수정 요청 DTO
class GloveStatusUpdateRequestDTO(CamelModel):
    status: str = Field(..., description="ACTIVE 또는 DELETED")
