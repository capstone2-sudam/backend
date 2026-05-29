#app/domains/user/service.py

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.domains.user import schema, model, repository
from app.domains.auth.session_service import SessionService

class UserService:
    # 회원 정보 등록
    @staticmethod
    async def register_user(db: AsyncSession, request: schema.SignUpRequestDTO) -> bool:
        # 1. 중복 아이디 검사
        if await repository.UserRepository.check_duplicate(db, request.login_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="이미 존재하는 아이디입니다."
            )
        
        # 2. 비밀번호 암호화 및 User 모델 객체 생성
        new_user = model.User(
            login_id=request.login_id,
            password=SessionService.get_password_hash(request.password),
            name=request.name
        )
        
        # 3. DB에 저장
        await repository.UserRepository.save(db, new_user)
        
        return True
    
    # 비밀번호 검증
    @staticmethod
    def verify_password(input_pw: str, encoded_pw: str) -> bool:
        return SessionService.verify_password(input_pw, encoded_pw)
    
    # 사용자 인증 처리
    @staticmethod
    async def authenticate_user(db: AsyncSession, request:schema.LoginRequestDTO) -> int:
        user = await repository.UserRepository.find_by_login_id(db, request.login_id)
 
        if not user or not UserService.verify_password(request.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="아이디 또는 비밀번호가 틀렸습니다."
            )
            
        return user.user_id
    
    # 회원 정보 삭제 (정보 삭제 시 세션 토큰 파기)
    @staticmethod
    async def delete_user(db: AsyncSession, session_token: str, user_id: int) -> bool:
        await repository.UserRepository.delete(db, user_id)
        await SessionService.destroy_session(session_token)
        return True
    
