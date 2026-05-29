# app/domains/user/schema.py

from pydantic import Field
from datetime import datetime
from typing import Optional
from app.core.schemas import CamelModel  # 공통 모델 임포트

class SignUpRequestDTO(CamelModel):
    login_id: str = Field(..., alias="loginId")
    password: str
    name: str

class LoginRequestDTO(CamelModel):
    login_id: str = Field(..., alias="loginId")
    password: str

class LoginResponseDTO(CamelModel):
    session_token: str = Field(..., alias="sessionToken")
    success: bool

class ProfileResponseDTO(CamelModel):
    login_id: str = Field(..., alias="loginId")
    name: str
    # 웅답 DTO에서 Optional을 제거하여 프론트엔드가 null 걱정 없이 쓰도록 변경
    created_at: datetime = Field(..., alias="createdAt")