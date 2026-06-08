# app/domains/streaming/schema.py

from typing import List, Optional
from pydantic import Field
from app.core.schemas import CamelModel

# 1. 수어 장갑의 센서 데이터 DTO (CD-07, CD-05 참조)
class RawGloveDTO(CamelModel):
    glove_id: str = Field(..., alias="gloveId")
    ntp_timestamp: int = Field(..., alias="ntpTimestamp")
    sequence_number: int = Field(..., alias="sequenceNumber")
    status_flag: int = Field(..., alias="statusFlag")
    # 🚨 16에서 8로 수정 (Roll, Pitch, Yaw, X, Y, Z, A, B)
    sensor_payload: List[float] = Field(..., min_length=13, max_length=13, alias="sensorPayload")
    
class ProcessedGloveDTO(CamelModel):
    glove_id: str = Field(..., alias="gloveId")
    ntp_timestamp: int = Field(..., alias="ntpTimestamp")
    sequence_number: int = Field(..., alias="sequenceNumber")
    status_flag: int = Field(..., alias="statusFlag")
    sensor_payload: List[float] = Field(..., min_length=14, max_length=14, alias="sensorPayload")


# 태블릿 카메라의 키포인트 데이터 DTO (MediaPipe만 거친 값 = extracted_raw)
class RawVideoDTO(CamelModel):
    timestamp: int # 시간 동기화용 정밀 타임스탬프 (서버 NTP 시간에 대한 타임스탬프)
    frame_number: int = Field(..., alias="frameNumber")

    # 데이터셋 구조에 맞춰 List[List[float]] (2차원 배열)로 수정
    face_keypoints: List[List[float]] = Field(..., alias="faceKeypoints")
    lip_keypoints: List[List[float]] = Field(..., alias="lipKeypoints")
    eyebrow_keypoints: List[List[float]] = Field(..., alias="eyebrowKeypoints")
    eye_keypoints: List[List[float]] = Field(..., alias="eyeKeypoints")
    pose_keypoints: List[List[float]] = Field(..., alias="poseKeypoints")
    left_hand_keypoints: List[List[float]] = Field(..., alias="leftHandKeypoints")
    right_hand_keypoints: List[List[float]] = Field(..., alias="rightHandKeypoints")

# TimeSynchronizer를 거친 '동기화 완료' 데이터 DTO
# 장갑 1프레임 + 영상 1프레임을 단순히 시간 짝만 맞춰둔 중간 데이터
class AlignedSignDTO(CamelModel):
    target_timestamp: int = Field(..., alias="targetTimestamp")
    left_glove_data: Optional[ProcessedGloveDTO] = Field(None, alias="leftGloveData")
    right_glove_data:Optional[ProcessedGloveDTO] = Field(None, alias="rightGloveData")
    video_data: Optional[RawVideoDTO] = Field(None, alias="videoData")

class VideoPackageMetadata(CamelModel):
    total_frames: int = Field(..., alias="totalFrames")
    fps: int

class VideoPackageRequestDTO(CamelModel):
    metadata: VideoPackageMetadata
    frames: List[RawVideoDTO] # 여러 프레임이 리스트 형태로 한 번에 들어옵니다.