# app/core/config.py
 
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # MySQL 연결 설정
    DB_URL: str
    REDIS_URL: str
    SESSION_EXPIRE_SECONDS: int = 86400

    class Config:
        env_file = ".env"

settings = Settings()