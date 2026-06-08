# app/domains/glove/repository.py

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.domains.glove import model

class GloveRepository:
    
    # 신규 수어 장갑을 데이터베이스에 등록
    @staticmethod
    async def save(db: AsyncSession, glove: model.GloveDevice) -> bool:
        db.add(glove)
        await db.commit()
        await db.refresh(glove)
        return True

    # 특정 userID 계정에 등록되어 있는 장갑 목록을 조회
    @staticmethod
    async def find_by_user_id(db: AsyncSession, user_id: int) -> list[model.GloveDevice]:
        result = await db.execute(
            select(model.GloveDevice).where(
                model.GloveDevice.user_id == user_id,
                model.GloveDevice.status != "DELETED"
                # 삭제된 장갑이 아닌 경우만
            )        
        )
        # 여러 건의 데이터를 리스트 형태로 반환
        return list(result.scalars().all())

    # 장갑 고유 ID로 특정 장갑의 상세 정보를 조회
    @staticmethod
    async def find_by_id(db: AsyncSession, glove_id: str) -> model.GloveDevice | None:
        result = await db.execute(
            select(model.GloveDevice).where(model.GloveDevice.glove_id == glove_id)
        )
        return result.scalar_one_or_none()

    # 특정 장갑을 삭제
    # @staticmethod
    # async def delete(db: AsyncSession, glove_id: str) -> bool:
    #     result = await db.execute(
    #         select(model.GloveDevice).where(model.GloveDevice.glove_id == glove_id)
    #     )
    #     glove = result.scalar_one_or_none()
        
    #     if glove:
    #         await db.delete(glove)
    #         await db.commit()
    #         return True
    #     return False