# Optional for refresh token / websocket scaling
# FastAPI에서 MySQL과 연결하기 위한 기본 세팅


# app/core/database.py

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

# 비동기 엔진 생성
engine = create_async_engine(settings.DB_URL, echo=False)

# 비동기 세션 팩토리
AsyncSessionLocal = sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)
Base = declarative_base()

# 의존성 주입 함수도 async 로 변경
async def get_db():
    async with AsyncSessionLocal() as db:
        yield db