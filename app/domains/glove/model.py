# app/domains/glove/model.py

from sqlalchemy import Column, Integer, String, CHAR
from app.core.database import Base

class GloveDevice(Base):
    __tablename__ = "glove_devices"

    # 수어 장갑 고유 ID (예: GL0001R)
    glove_id = Column(String(7), primary_key=True, index=True)
    
    # 해당 장갑을 등록한 의료진 계정 ID
    # (추후 users 테이블의 user_id와 ForeignKey로 묶을 수도 있습니다)
    user_id = Column(Integer, nullable=False, index=True)
    
    # 왼쪽(L)/오른쪽(R) 식별용
    direction = Column(CHAR(1), nullable=False)
    
    # 의료진이 식별하기 쉬운 별칭 (예: 제1진료실 예비용)
    nickname = Column(String(50))
    
    # 장갑 상태 (예: ACTIVE, DELETED)
    status = Column(String(20), default="ACTIVE")