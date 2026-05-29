# app/domains/translation/repository.py

from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.translation import model

# translation_log 테이블에 접근하여 데이터를 저장하고 조회하는 기본적인 DB 로직
class TranslationLogRepository:
    # 번역 내역 저장
    @staticmethod
    async def save(db: AsyncSession, log_data: model.TranslationLog) -> bool:
        db.add(log_data)
        await db.commit()
        await db.refresh(log_data)
        return True