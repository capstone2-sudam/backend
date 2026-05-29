# app/core/dependencies.py
# API 요청이 들어올 때마다 헤더의 토큰이 Redis에 있는 지 검사

from fastapi import Depends, HTTPException, status, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis_client import redis_db
from app.domains.user.repository import UserRepository
from app.domains.auth.session_service import SessionService
from app.domains.user.model import User

# Swagger에 정의된 'sessionToken' 헤더
api_key_header = APIKeyHeader(name="sessionToken", auto_error=False)

async def get_current_user(
    token: str = Security(api_key_header), 
    db: AsyncSession = Depends(get_db)
) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="인증 토큰이 없습니다. 헤더에 sessionToken을 포함해주세요."
        )
    
    # 🌟 SessionService의 get_user_id 메서드를 호출하도록 캡슐화 보완
    user_id = await SessionService.get_user_id(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="만료되었거나 유효하지 않은 세션입니다. 다시 로그인해주세요."
        )
    
    user = await UserRepository.find_by_user_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="존재하지 않는 사용자입니다."
        )
    
    return user