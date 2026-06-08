# app/domains/glove/service.py

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.domains.glove import schema, model, repository

class GloveService:

    # +verifyDeviceActive(gloveId: String): boolean
    # 장갑 하드웨어가 서버에 TCP 접속을 요청할 때, 해당 기기가 DB에 저장되어 있고 현재 활성화 상태인지 검증함
    # INACTIVE일 때는 연결 설정이 되어 있지 않은 장갑이라 처리
    @staticmethod
    async def verify_device_active(db: AsyncSession, glove_id: str) -> bool:
        # 1) Repository를 통해 DB에서 장갑 고유 ID로 기기 정보 조회
        glove = await repository.GloveRepository.find_by_id(db, glove_id)

        # 2) DB에 등록되지 않은 기기라면 Flase 반환 (미등록 기기 차단)
        if not glove: 
            return False

        return glove.status == "ACTIVE"

    # -verifyOwnership(gloveId: String, userId: Int): boolean
    # 타인의 장갑 데이터를 무단으로 삭제하거나 조작하는 것을 방지하기 위해 해당 장갑이 요청을 보낸 사용자의 소유가 맞는 지 대조하여 검증
    @staticmethod
    async def verify_ownership(db: AsyncSession, glove_id: str, user_id: int) -> bool:
        glove = await repository.GloveRepository.find_by_id(db, glove_id)
        if not glove:
            return False
        return glove.user_id == user_id

    # +addGlove(data: GloveRequestDTO): boolean
    # 신규 장갑을 DB에 추가함
    @staticmethod
    async def add_glove(db: AsyncSession, user_id: int, request: schema.GloveRequestDTO) -> bool:
        # 1) DB에 이미 존재하는 장갑인지 먼저 조회
        existing_glove = await repository.GloveRepository.find_by_id(db, request.device_id)
        if existing_glove:
            existing_glove.status = "INACTIVE"
            existing_glove.user_id = user_id
            if request.nickname:
                existing_glove.nickname = request.nickname  # 💡 닉네임 갱신 추가
            await db.commit()
            return True
        
        # 2) 새 장갑일 경우 ID의 마지막 글자(L/R)를 추출해 방향(direction) 설정
        direction = request.device_id[-1].upper() if request.device_id else "U"

        # 3) DB 저장을 위한 엔티티(Model) 객체 생성
        new_glove = model.GloveDevice(
            glove_id=request.device_id,
            user_id=user_id,
            direction=direction,
            nickname=request.nickname,
            status="INACTIVE"
        )

        return await repository.GloveRepository.save(db, new_glove)

    # +getGlovesByUser(userId: int): List<GloveResponseDTO>
    # 사용자별 장갑 목록을 반환
    @staticmethod
    async def get_gloves_by_user(db: AsyncSession, user_id: int) -> list[schema.GloveResponseDTO]:
        gloves = await repository.GloveRepository.find_by_user_id(db, user_id)

        # DB 엔티티 리스트를 -> 응답용 DTO 리스트로 매핑(Mapping)
        return [
            schema.GloveResponseDTO(
                glove_id=glove.glove_id,
                user_id=glove.user_id,
                direction=glove.direction,
                nickname=glove.nickname,
                status=glove.status
            )
            for glove in gloves
        ]

    # +deleteGlove(gloveId: String): boolean
    # 장갑 삭제
    @staticmethod
    async def delete_glove(db: AsyncSession, glove_id: str, user_id: int) -> bool:
        # 1) 본인 장갑이 맞는지 소유권 검증 (보안)
        is_owner = await GloveService.verify_ownership(db, glove_id, user_id)
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="해당 장갑을 삭제할 권한이 없거나 존재하지 않는 장갑입니다."
            )

        glove = await repository.GloveRepository.find_by_id(db, glove_id)
        if glove:
            glove.status = "DELETED"
            await db.commit()
            return True
            
        return False
    
    @staticmethod
    async def update_glove_status(db: AsyncSession, glove_id: str, user_id: int, request: schema.GloveStatusUpdateRequestDTO) -> bool:
        is_owner = await GloveService.verify_ownership(db, glove_id, user_id)

        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="해당 장갑의 상태를 변경할 권한이 없거나 존재하지 않는 장갑입니다."
            )
        
        glove = await repository.GloveRepository.find_by_id(db, glove_id)
        if glove:
            glove.status = request.status
            await db.commit()
            return True
        return False