# app/domains/glove/schema.py

from pydantic import Field
from typing import Optional
from app.core.schemas import CamelModel

# 1. 장갑 등록 요청 DTO
class GloveRequestDTO(CamelModel):
    ssid: str
    password: str
    ip: str
    device_id: str = Field(..., alias="deviceId")

# 2. 장갑 정보 응답 DTO
class GloveResponseDTO(CamelModel):
    glove_id: str = Field(..., alias="gloveId")
    user_id: int = Field(..., alias="userId")
    direction: str
    nickname: Optional[str] = None
    
# 3. 장갑 상태 수정 요청 DTO
class GloveStatusUpdateRequestDTO(CamelModel):
    status: str = Field(..., description="ACTIVE 또는 DELETED")
