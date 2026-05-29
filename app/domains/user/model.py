# app/domains/user/model.py 
# DB 엔티티

from sqlalchemy import Column, Integer, String, TIMESTAMP, func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    # 이미지 명세서와 100% 매칭
    user_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    login_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(50), nullable=False)
    password = Column(String(255), nullable=False)  # 해싱된 비밀번호 저장용으로 255자 넉넉하고 좋습니다.
    
    # DB 자체에서 현재 시간이 기본으로 들어가도록 설정 (Not Null)
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)