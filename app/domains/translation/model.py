# app/domains/translation/model.py

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base

class TranslationLog(Base):
    __tablename__ = "translation_logs"

    # 로그 고유 식별자
    log_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 의료진 계정 ID
    user_id = Column(Integer, nullable=False, index=True)
    
    # 수어 입력 시 사용된 장갑 ID (텍스트->수어 모드일 경우 null일 수 있음)
    glove_id = Column(String(50), nullable=True)
    
    # 번역 방향 ('SIGN_TO_TEXT' 또는 'TEXT_TO_SIGN')
    direction = Column(String(20), nullable=False)
    
    # 수어 번역용 데이터의 JSON 파일이 저장된 서버 내 경로
    sign_file_path = Column(String(255), nullable=True)
    
    # 번역된 한국어 결과 또는 의료진이 입력한 한국어 원문
    text_content = Column(Text, nullable=True)
    
    # 아바타 구동용 JSON 데이터가 저장된 서버 내 파일 경로
    avatar_file_path = Column(String(255), nullable=True)
    
    # 처리 결과 ('SUCCESS', 'FAILED_MODEL', 'FAILED_NETWORK' 등)
    status = Column(String(20), default="SUCCESS")
    
    # 번역 요청부터 출력까지의 시스템 처리 소요 시간(ms)
    latency_ms = Column(Integer, nullable=True)
    
    # 로그 발생 일시
    created_at = Column(DateTime(timezone=True), server_default=func.now())