# from fastapi import FastAPI
# from app.core.database import engine, Base

# # 도메인별 라우터 임포트
# from app.domains.auth.router import router as auth_router
# from app.domains.user.router import router as user_router

# # 앱 시작 시 DB 테이블 자동 생성 (설계 명세서 기반)
# Base.metadata.create_all(bind=engine)

# app = FastAPI(title="수담수담 API (DDD Architecture)")

# # 라우터 등록
# app.include_router(auth_router)
# app.include_router(user_router)

# @app.get("/")
# def health_check():
#     return {"status": "ok", "message": "SudamSudam Phase 1 Backend is Running!"}

# app/main.py
# app/main.py

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, HTTPException

from app.core.database import engine, Base
from app.domains.user.router import router as user_router
from app.domains.glove.router import router as glove_router
from app.domains.translation.router import router as translation_router
from app.domains.streaming.router import router as streaming_router

# 1. 앱 시작 시 비동기로 DB 테이블을 자동 생성하는 Lifespan 관리
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        # 선언된 SQLAlchemy Base 모델들을 바탕으로 실제 MySQL 테이블 생성
        await conn.run_sync(Base.metadata.create_all)
    
    print("--- 등록된 API 경로들 ---")
    for route in app.routes:
        if hasattr(route, "path"):
            print(f"경로: {route.path}")
    print("-------------------------")
    
    yield

# 2. FastAPI 애플리케이션 초기화
app = FastAPI(
    title="수담수담 API (App Server)",
    description="병원 진료실 내 수어-텍스트 양방향 의사소통 지원 시스템 백엔드",
    version="1.0.0",
    lifespan=lifespan
)

# 3. CORS 미들웨어 세팅 (Flutter 및 프론트엔드 통신 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발 중에는 모두 허용, 운영 시에는 프론트엔드 도메인만 지정
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. 글로벌 에러 핸들러 (Swagger 명세서 규격에 맞춘 포맷 통일)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    code = "AUTH_REQUIRED" if exc.status_code == 401 else "FORBIDDEN_ACCESS"
    if exc.status_code == 400:
        code = "BAD_REQUEST"
        
    from app.core.schemas import ErrorResponse
    error_content = ErrorResponse(code=code, message=exc.detail)

    return JSONResponse(
        status_code=exc.status_code,
        content=error_content.model_dump(by_alias=True)
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": "VALIDATION_ERROR",
            "message": "입력 데이터 규격 형식이 올바르지 않거나 필수 값이 누락되었습니다.",
            "detail": exc.errors()
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"code": "SERVER_ERROR", "message": f"서버 내부 오류가 발생했습니다: {str(exc)}"}
    )

# 5. 라우터(API 엔드포인트) 등록
# 추후 장갑(Glove), 번역(Translation) 라우터도 이곳에 추가하게 됩니다.
app.include_router(user_router)
app.include_router(glove_router)
app.include_router(translation_router)
app.include_router(streaming_router)

# 6. 서버 상태 확인용 헬스체크 엔드포인트
@app.get("/", tags=["Health Check"])
async def health_check():
    return {"status": "ok", "message": "수담수담 App Server가 정상적으로 실행 중입니다!"}