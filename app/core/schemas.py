# app/core/schemas.py

from pydantic import BaseModel, ConfigDict, AliasGenerator
from typing import Optional


class CamelModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,  # 파이썬 변수명(snake) 입력도 허용
        alias_generator=AliasGenerator(
            validation_alias=lambda x: x,  # 입력받을 때 규칙
            serialization_alias=lambda x: "".join(
                word.capitalize() if i > 0 else word 
                for i, word in enumerate(x.split("_"))
            )  # 출력할 때 카멜케이스로 자동 변환하는 규칙
        )
    )

class ErrorResponse(CamelModel):
    code: str
    message: str

class SuccessResponseDTO(CamelModel):
    success: bool
    message: Optional[str] = None