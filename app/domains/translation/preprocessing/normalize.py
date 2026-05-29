# app/domains/translation/preprocessing/normalize.py

import numpy as np
import copy

class NormalizationProcessor:
    # 처리할 키포인트 그룹 리스트
    KEYPOINT_GROUPS = [
    'face_keypoints', 'lip_keypoints', 'eyebrow_keypoints', 
    'eye_keypoints', 'pose_keypoints', 'left_hand_keypoints', 'right_hand_keypoints'    
    ]

    def __init__(self):
        self.last_shoulder_center = None
        self.last_shoulder_dist = None

    # 번역용 AI 모델 학습을 위한 정규화 함수
    # 어깨 중심 영점화 + 어깨 너비 기준 전체 스케일링 수행
    def normalize_sequence(self, frames: list[dict]) -> list[dict]:
        normalized_frames = []

        for frame in frames:
            out_frame = {'frame_number': frame['frame_number'], 'timestamp': frame['timestamp']}
            # 각 파트별 데이터를 Numpy 배열로 변환
            temp_data = {}
            for key in self.KEYPOINT_GROUPS:
                temp_data[key] = np.array(frame.get(key, []), dtype=np.float32)

            pose = temp_data['pose_keypoints']
            pose_structure_valid = (pose.ndim == 2 and pose.shape[1] == 3 and len(pose) >= 6)
            shoulders_valid = (
                pose_structure_valid and 
                not np.allclose(pose[0], 0.0) and 
                not np.allclose(pose[1], 0.0)
            )

            # [Step 3-1: 손목 및 얼굴 부위 앵커 조립 (Anchor Merging)]
            # 0: 좌측어깨, 1: 우측어깨, 4: 좌측손목, 5: 우측손목
            # SELECTED_POSE_INDICES = [11, 12, 13, 14, 15, 16, 23, 24]
            if shoulders_valid:
                left_hand = temp_data['left_hand_keypoints'].copy()
                if left_hand.ndim == 2 and left_hand.shape[1] == 3 and len(left_hand) > 0 and not np.allclose(left_hand, 0.0):
                    left_hand += (pose[4] - left_hand[0])

                right_hand = temp_data['right_hand_keypoints'].copy()
                if right_hand.ndim == 2 and right_hand.shape[1] == 3 and len(right_hand) > 0 and not np.allclose(right_hand, 0.0):
                    right_hand += (pose[5] - right_hand[0])
                
                # [Step 3-2: 영점화(Centering) 및 스케일링(Scaling)]
                self.last_shoulder_center = (pose[0] + pose[1]) / 2.0
                self.last_shoulder_dist = max(np.linalg.norm(pose[0] - pose[1]), 1e-6)
            
            # 정규화 수행 (현재 프레임 어깨가 없어도, 캐싱된 과거 정보 활용 가능!)
            if self.last_shoulder_center is not None and self.last_shoulder_dist is not None:
                for key in self.KEYPOINT_GROUPS:
                    pts = temp_data[key]

                    if len(pts) == 0 or pts.ndim != 2 or pts.shape[1] != 3:
                        out_frame[key] = []
                        continue

                    if np.allclose(pts, 0.0):
                        out_frame[key] = pts.tolist()
                        continue
                    
                    # 현재 어깨가 안 보여도, 과거에 저장해둔 어깨 크기(last_shoulder_dist)로 안정적으로 나눔!
                    pts = (pts - self.last_shoulder_center) / self.last_shoulder_dist
                    out_frame[key] = np.round(pts.astype(np.float32), 6).tolist()
            else:
                # 초기화 단계 (한 번도 어깨를 못 본 경우)
                for key in self.KEYPOINT_GROUPS:
                    pts = temp_data[key]
                    out_frame[key] = np.round(pts, 6).tolist() if (len(pts) > 0 and pts.ndim == 2) else []
        
            normalized_frames.append(out_frame)
        
        return normalized_frames