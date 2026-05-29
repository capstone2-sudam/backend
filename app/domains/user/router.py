# app/domains/user/router.py

from fastapi import APIRouter, Depends, status, HTTPException, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domains.user import schema, service, model
from app.domains.auth.session_service import SessionService
from app.domains.user.repository import UserRepository
from app.core.schemas import SuccessResponseDTO

router = APIRouter(prefix="/users", tags=["Users"])
api_key_header = APIKeyHeader(name="sessionToken", auto_error=False)

# 1. 회원가입
@router.post("/signup", response_model=SuccessResponseDTO)
async def sign_up(request: schema.SignUpRequestDTO, db: AsyncSession = Depends(get_db)):
    await service.UserService.register_user(db, request)
    return SuccessResponseDTO(success=True, message="회원가입 완료")

# 2. 로그인
@router.post("/login", response_model=schema.LoginResponseDTO) # schema.py에 LoginResponseDTO 정의 필요
async def login(request: schema.LoginRequestDTO, db: AsyncSession = Depends(get_db)):
    # 비밀번호 검증 등의 비즈니스 로직을 Service로 위임
    # 1. Service는 인증 후 user_id를 반환
    user_id = await service.UserService.authenticate_user(db,request)
    
    # 2. SessionService를 통해 토큰 발급
    token = await SessionService.create_session(user_id)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="아이디 또는 비밀번호가 틀렸습니다."
        )
    
    # 3. schema.LoginResponseDTO가 아닌 schema.LoginResponse 사용
    return schema.LoginResponseDTO(session_token=token, success=True)

# 3. 로그아웃
@router.post("/logout", response_model=SuccessResponseDTO)
async def logout(token: str = Security(api_key_header)):
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="토큰이 없습니다.")
    
    # Redis에서 토큰 삭제 (로그아웃 처리)
    await SessionService.destroy_session(token)
    return SuccessResponseDTO(success=True, message="로그아웃 완료")

# 4. 내 정보 조회
@router.get("/me", response_model=schema.ProfileResponseDTO)
async def get_my_profile(current_user: model.User = Depends(get_current_user)):
    return schema.ProfileResponseDTO(
        login_id=current_user.login_id,
        name=current_user.name,
        created_at=current_user.created_at
    )

# 5. 회원 탈퇴
@router.delete("/me", response_model=SuccessResponseDTO)
async def delete_my_account(
    token: str = Security(api_key_header),
    db: AsyncSession = Depends(get_db),
    current_user: model.User = Depends(get_current_user)
):
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="토큰이 없습니다.")

    # Service 단에서 DB 삭제와 Redis 토큰 삭제를 모두 수행하도록 파라미터 전달 (current_user.user_id 주의)
    await service.UserService.delete_user(db, token, current_user.user_id)

    return SuccessResponseDTO(success=True, message="회원탈퇴 완료")