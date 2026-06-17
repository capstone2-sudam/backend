# app/domains/streaming/websocket_manager.py

# 장갑 연결 관리 및 메모리에 데이터를 임시로 쌓아두는 '버퍼 매니저'
import os
import json
import uuid
import time
import asyncio
from datetime import datetime
from typing import Dict, List
from fastapi import WebSocket

from app.domains.streaming import schema

class GloveWebSocketManager:
    def __init__(self):
        # 현재 연결된 장갑들의 웹소켓 객체 관리 { "GL0001R": WebSocket, ... }
        self.active_connections: Dict[str, WebSocket] = {}
        # 장갑별 센서 데이터를 쌓아둘 메모리 버퍼 { "GL0001R": [RawGloveDTO, RawGloveDTO, ...], ... }
        self.session_buffers: Dict[str, List[schema.RawGloveDTO]] = {} 

    # ESP32 장갑이 백엔드에 웹소켓 연결을 요청하면 가장 먼저 실행됨
    # 장갑 연결 수락 및 시간 동기화 수행
    async def connect(self, websocket: WebSocket, glove_id: str):
        await websocket.accept()
        self.active_connections[glove_id] = websocket
        self.session_buffers[glove_id] = [] # 버퍼 초기화
    
        # [ESP32 연동] 연결 직후 서버의 현재 시간을 밀리초로 전송
        current_server_time_ms = int(time.time() * 1000)
        await websocket.send_text(f"SYNC,{current_server_time_ms}")
        print(f"[WS] 장갑 {glove_id} 연결됨. SYNC 시간 전송: {current_server_time_ms}")

    def disconnect(self, glove_id: str):
        # 장갑 연결 해제
        if glove_id in self.active_connections:
            del self.active_connections[glove_id]
        # 연결이 끊겨도 버퍼는 번역 요청 시 사용할 수 있도록 임시 유지
        print(f"[WS] 장갑 {glove_id} 연결 끊김.")


    async def process_raw_packet(self, glove_id: str, raw_string: str):
        try:
            parts = raw_string.split(",")
            if len(parts) == 14: # ⭐ 패킷 양식에 따라 길이 조절하기 
                # 0 ~ 90도 값으로 flex 센서 값 전처리하기
                ntp_timestamp = int(parts[0])
                # 인덱스 1번부터 끝까지(총 13개) float으로 변환하여 배열 생성
                sensor_payload = [float(p) for p in parts[1:]]

                # 스키마에 정의해둔 RawGloveDTO 규격에 맞춰 생성
                dto = schema.RawGloveDTO(
                    glove_id=glove_id,
                    ntp_timestamp=ntp_timestamp,
                    sequence_number=len(self.session_buffers[glove_id]) + 1, 
                    status_flag=1, 
                    sensor_payload=sensor_payload
                )

                self.session_buffers[glove_id].append(dto)

                if len(self.session_buffers[glove_id]) > 10000:
                  self.session_buffers[glove_id].pop(0)
                
                if dto.sequence_number % 10 == 0:
                     print(f"[WS Data] 장갑 {glove_id} 정상 수신 중... "
                           f"(누적: {dto.sequence_number}개) | "
                           f"마지막 값: Time={ntp_timestamp}, Sensors={sensor_payload}")

            else:
                # 패킷 길이가 9개가 아닐 때 (잘렸거나 잘못된 데이터)
                print(f"[WS Warning] 패킷 길이 오류: 기대값 13, 실제값 {len(parts)} | 데이터: {raw_string}")

        except Exception as e:
            print(f"[WS Error] 패킷 파싱 실패: {raw_string} | Error: {e}")
        
    # 번역 요청 시 호출됨 (TranslationService에서 사용)
    # 해당 장갑의 버퍼 데이터를 모두 반환하고 버퍼를 비움 (Flush)
    def get_and_flush_buffer(self, glove_id: str) -> List[dict]:
        if glove_id not in self.session_buffers or not self.session_buffers[glove_id]:
            return []
        
        # 1. 버퍼에 쌓인 데이터 가져오기
        buffered_dtos = self.session_buffers[glove_id]
        
        # 2. 버퍼 비우기 (다음 동작 녹화를 위해 초기화)
        self.session_buffers[glove_id] = []
        
        # 3. 딕셔너리로 변환 (TimeSync 함수에 넣기 위해 by_alias 적용)
        raw_dict_list = [dto.model_dump(by_alias=True) for dto in buffered_dtos]
        
        # 4. 백업: Raw 데이터 로컬 파일 저장
        self.save_raw_data_to_storage(glove_id, raw_dict_list)

        return raw_dict_list
    
    # Raw 센서 데이터를 Json으로 저장 (디버깅 및 추후 재학습용)
    def save_raw_data_to_storage(self, glove_id: str, raw_data: List[dict]):
        now = datetime.now()
        today_str = now.strftime("%Y%m%d")
        # 🌟 파일명에 넣을 시/분/초 추출 (예: 14시 30분 45초 -> "143045")
        time_str = now.strftime("%H%M%S")

        save_dir = os.path.join("app", "storage", "streaming", "raw_glove", glove_id, today_str)
        os.makedirs(save_dir, exist_ok=True)

        short_uuid = uuid.uuid4().hex[:4] # 혹시 모를 파일명 중복을 방지하기 위한 짧은 난수
        file_name = f"raw_{glove_id}_{time_str}_{short_uuid}.json"

        file_path = os.path.join(save_dir, file_name)

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(raw_data, f, ensure_ascii=False)
        except Exception as e:
            print(f"[Storage Error] Raw 데이터 저장 실패: {e}")

    async def send_command(self, glove_id: str, command: str) -> bool:
        """ESP32 장갑으로 제어 명령(START/END)을 전송합니다."""
        if glove_id in self.active_connections:
            ws = self.active_connections[glove_id]
            try:
                await ws.send_text(f"CMD,{command}")
                print(f"[WS] 장갑 {glove_id}로 명령 전송: CMD,{command}")
                return True
            except Exception as e:
                print(f"[WS] 명령 전송 실패: {e}")
                return False
        return False

# 싱글톤 인스턴스 생성 (라우터에서 import하여 사용)
glove_manager = GloveWebSocketManager()