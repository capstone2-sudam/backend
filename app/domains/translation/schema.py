# app/domains/translation/schema.py

from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime
from pydantic import Field
from app.core.schemas import CamelModel
from app.domains.streaming import schema as streaming_schema

# 텍스트 -> 한국수어(3D 아바타) 생성 요청 DTO
class GenerateSignRequestDTO(CamelModel):
    input_text: str = Field(..., alias="inputText", description="의료진이 입력한 한국어 안내 문구")

class TextTranslationResponseDTO(CamelModel):
    success: bool
    text_content: str = Field(..., alias="textContent", description="번역된 텍스트 결과")

# AI 서버 전송용 정렬된 데이터
# 1차원 배열로 평탄화된 최종 전송용 데이터
class AlignedSignDTO(CamelModel):
    timestamp: int
    left_sensor_payload: List[float] = Field(..., alias="leftSensorPayload")
    right_sensor_payload: List[float] = Field(..., alias="rightSensorPayload")
    frame_number: int = Field(..., alias="frameNumber")
    face_keypoints: List[List[float]] = Field(..., alias="faceKeypoints")
    lip_keypoints: List[List[float]] = Field(..., alias="lipKeypoints")
    eyebrow_keypoints: List[List[float]] = Field(..., alias="eyebrowKeypoints")
    eye_keypoints: List[List[float]] = Field(..., alias="eyeKeypoints")
    pose_keypoints: List[List[float]] = Field(..., alias="poseKeypoints")
    left_hand_keypoints: List[List[float]] = Field(..., alias="leftHandKeypoints")
    right_hand_keypoints: List[List[float]] = Field(..., alias="rightHandKeypoints")

    # Streaming DTO를 받아서 Translation DTO로 변환
    @classmethod
    def from_streaming_dto(cls, data: streaming_schema.AlignedSignDTO):
        v_data = data.video_data
        gl_data = data.left_glove_data
        gr_data = data.right_glove_data

        return cls(
            timestamp=data.target_timestamp,
            frame_number=v_data.frame_number if v_data else 0,
            # 장갑 데이터가 없으면 0 배열, 있으면 실제 값
            left_sensor_payload=gl_data.sensor_payload if gl_data else [0.0] * 14,
            right_sensor_payload=gr_data.sensor_payload if gr_data else [0.0] * 14,
            face_keypoints=v_data.face_keypoints if v_data else [],
            lip_keypoints=v_data.lip_keypoints if v_data else [],
            eyebrow_keypoints=v_data.eyebrow_keypoints if v_data else [],
            eye_keypoints=v_data.eye_keypoints if v_data else [],
            pose_keypoints=v_data.pose_keypoints if v_data else [],
            left_hand_keypoints=v_data.left_hand_keypoints if v_data else [],
            right_hand_keypoints=v_data.right_hand_keypoints if v_data else []
        )


class AnimationBlockDTO(BaseModel):
    StartTime: float
    EndTime: float
    BlockType: str
    BlockValue: str
    BlockValueText: str
    BlockExtraData: List[Any] = []

# 2. 번역/생성 결과 반환 DTO (생성된 키포인트 또는 결과 텍스트)
class GeneratedSignDTO(BaseModel):
    SequenceHandBoth: List[AnimationBlockDTO] = []
    SequenceHandRight: List[AnimationBlockDTO] = []
    SequenceHandLeft: List[AnimationBlockDTO] = []
    SequenceBody: List[AnimationBlockDTO] = []
    SequenceFace: List[AnimationBlockDTO] = []
    SequenceMouth: List[AnimationBlockDTO] = []
    SourceText: Optional[str] = ""
    
    # 💡 AI 응답에는 없지만, Flutter 프론트엔드에서 성공 여부를 체크할 때 
    # 편하게 쓰시라고 기본값(True)으로 끼워 넣습니다.
    success: bool = True