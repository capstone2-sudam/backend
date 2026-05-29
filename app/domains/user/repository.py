# app/domains/user/repository.py
# DB와 직접 소통하여 데이터를 가져오고 저장하는 역할

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.domains.user import model

class UserRepository:
    @staticmethod
    async def save(db: AsyncSession, user: model.User) -> bool:
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return True
    
    @staticmethod
    async def check_duplicate(db: AsyncSession, login_id: str) -> bool:
        result = await db.execute(
            select(model.User).where(model.User.login_id == login_id)
        )
        # 존재하면 True, 없으면 False 반환
        return result.scalar_one_or_none() is not None
    
    @staticmethod
    async def find_by_user_id(db: AsyncSession, user_id: int) -> model.User | None:
        result = await db.execute(
            select(model.User).where(model.User.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def find_by_login_id(db: AsyncSession, login_id: str) -> model.User | None:
        result = await db.execute(
            select(model.User).where(model.User.login_id == login_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def delete(db: AsyncSession, user_id: int) -> bool:
        result = await db.execute(
            select(model.User).where(model.User.user_id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            await db.delete(user)
            await db.commit()
            return True
        return False