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
        
        if not video_frames:
            return []
        
        left_glove_frames = left_glove_frames or []
        right_glove_frames = right_glove_frames or []

        # 1. 타임스탬프 리스트 추출 및 오름차순 정렬
        left_glove_frames = sorted(left_glove_frames, key=lambda x: x['ntpTimestamp'])
        left_timestamps = [g['ntpTimestamp'] for g in left_glove_frames]

        right_glove_frames = sorted(right_glove_frames, key=lambda x: x['ntpTimestamp'])
        right_timestamps = [g['ntpTimestamp'] for g in right_glove_frames]

        # ==============================================================
        # 💡 [핵심 추가 로직] 교집합(Intersection) 시간 구간 계산 (메모 로직 적용)
        # ==============================================================
        # 기본적으로 영상의 시작과 끝을 전체 구간으로 잡습니다.
        valid_start = video_frames[0]['timestamp']
        valid_end = video_frames[-1]['timestamp']

        # 왼쪽 장갑 데이터가 존재하면, 교집합 구간을 더 짧은 쪽으로 갱신합니다.
        if left_timestamps:
            valid_start = max(valid_start, left_timestamps[0])
            valid_end = min(valid_end, left_timestamps[-1])
            
        # 오른쪽 장갑 데이터가 존재하면, 한 번 더 교집합 구간을 축소합니다.
        if right_timestamps:
            valid_start = max(valid_start, right_timestamps[0])
            valid_end = min(valid_end, right_timestamps[-1])
    
        # 유효 구간(가장 늦게 시작하고 가장 일찍 끝난 공통 구간) 내에 있는 영상 프레임만 필터링합니다.
        filtered_video_frames = [
            v for v in video_frames 
            if valid_start <= v['timestamp'] <= valid_end
        ]

        aligned_data = []

        # ==============================================================
        # 2. 필터링된 영상 프레임을 순회하며 장갑 데이터 매칭
        # ==============================================================
        for v in filtered_video_frames:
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