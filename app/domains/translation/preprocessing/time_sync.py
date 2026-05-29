# app/domains/translation/preprocessing/time_sync.py

import bisect
from typing import List, Optional

class TimeSynchronizer:
    @classmethod
    def align_dual(
        cls, 
        video_frames: List[dict], 
        left_glove_frames: List[dict], 
        right_glove_frames: List[dict],
        max_time_diff_ms: int = 150
    ) -> List[dict]:
        """
        영상 프레임의 타임스탬프를 기준으로 가장 가까운 장갑 데이터를 매칭합니다.
        
        :param video_frames: 전처리가 완료된 비디오 프레임 (30fps)
        :param glove_frames: 버퍼에 쌓여있던 장갑 센서 데이터 (좌/우)
        :param max_time_diff_ms: 허용 오차 (기본 150ms). 초과 시 None 처리
        """
        aligned_data = []


        # 이진 탐색 가속을 위한 타임스탬프 리스트 추출 및 오름차순 보장
        left_glove_frames = sorted(left_glove_frames, key=lambda x: x['ntpTimestamp'])
        left_timestamps = [g['ntpTimestamp'] for g in left_glove_frames]

        right_glove_frames = sorted(right_glove_frames, key=lambda x: x['ntpTimestamp'])
        right_timestamps = [g['ntpTimestamp'] for g in right_glove_frames]

        for v in video_frames:
            v_time = v['timestamp']
            
           # --- 1. 왼쪽 장갑 최적 매칭 검색 ---
            matched_left = cls._find_closest_packet(v_time, left_glove_frames, left_timestamps, max_time_diff_ms)
            
            # --- 2. 오른쪽 장갑 최적 매칭 검색 ---
            matched_right = cls._find_closest_packet(v_time, right_glove_frames, right_timestamps, max_time_diff_ms)
            
            # --- 3. 멀티 엔티티 중간 DTO 딕셔너리 조립 ---
            aligned_data.append({
                "targetTimestamp": v_time,
                "videoData": v,
                "leftGloveData": matched_left,
                "rightGloveData": matched_right
            })

        return aligned_data
    
    # 특정 
    @classmethod
    def _find_closest_packet(
        cls, 
        target_time: int, 
        frames: List[dict], 
        timestamps: List[int], 
        max_diff: int
    ) -> Optional[dict]:
        
        if not frames:
            return None
        
        idx = bisect.bisect_left(timestamps, target_time)
        closest = None

        if idx == 0:
            closest = frames[0]
        elif idx == len(frames):
            closest = frames[-1]
        else:
            diff_left = target_time - timestamps[idx - 1]
            diff_right = timestamps[idx] - target_time
            closest = frames[idx - 1] if diff_left <= diff_right else frames[idx]

        if closest and abs(closest['ntpTimestamp'] - target_time) <= max_diff:
            return closest
        return None