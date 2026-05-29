# app/domains/auth/session_service.py

# Redis 기반 SessionService
# 안전한 난수를 생성해 Redis에 저장하는 서비스

import secrets
from app.core.redis_client import redis_db
from app.core.config import settings
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class SessionService:
    # 회원가입 시 비밀번호를 안전하게 해싱(암호화)하여 저장할 때 사용
    @staticmethod
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)
    
    # 로그인 시 사용자가 입력한 비밀번호와 DB에 저장된 암호문을 대조
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)
    
    # 사용자가 로그인을 성공했을 때, 세션 토큰 발급
    @staticmethod
    async def create_session(user_id: int) -> str:
        # 1. 안전하고 긴 랜덤 문자열(토큰) 생성
        session_token = secrets.token_urlsafe(32)
        
        # 2. Redis에 저장 (Key: 토큰, Value: user_id, 만료시간 설정)
        redis_key = f"session:{session_token}"
        await redis_db.set(redis_key, str(user_id), ex=settings.SESSION_EXPIRE_SECONDS)
        
        return session_token
    
    # 사용자가 로그아웃 및 회원 탈퇴 시 세션 토큰 만료 / 파기
    @staticmethod
    async def destroy_session(session_token: str) -> bool:
        # Redis에서 토큰 완전 삭제 (진정한 로그아웃)
        result = await redis_db.delete(f"session:{session_token}")
        # Redis의 delete 명령어는 실제로 삭제된 데이터의 개수를 반환
        # 정상적으로 삭제가 되었다면 1(0보다 큰 값)이 반환되므로, 로그아웃이 성공적으로 처리되었는 지 여부를 True, False로 명확하게 변환해 줌.
        return result > 0 
    
    # 세션 토큰을 기반으로 Redis에서 유저 고유 ID를 조회
    @staticmethod
    async def get_user_id(session_token:str) -> int | None:
        redis_key = f"session:{session_token}"
        user_id_str = await redis_db.get(redis_key)
        if not user_id_str:
            return None
        
        await redis_db.expire(redis_key, settings.SESSION_EXPIRE_SECONDS)
        return int(user_id_str)