# app/domains/streaming/router.py

import time
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.domains.streaming.websocket_manager import glove_manager
from app.domains.glove.service import GloveService # 추가

# 프리픽스를 /ws로 설정하여 통신 관련 엔드포인트들을 묶습니다.
router = APIRouter(prefix="/ws", tags=["Streaming"])

@router.get("/server-time", summary="서버 시간 동기화")
async def get_server_time():
    """
    태블릿(Flutter) 앱에서 카메라 프레임 추출 시 
    시간을 동기화(Offset 계산)하기 위해 호출하는 API입니다.
    """
    current_time_ms = int(time.time() * 1000)
    return {"serverTime": current_time_ms}

@router.websocket("/glove/{glove_id}")
async def websocket_glove_endpoint(websocket: WebSocket, glove_id: str):
    """
    ESP32 스마트 장갑이 연결되는 웹소켓 엔드포인트입니다.
    접속 예시: ws://192.168.0.100:8000/ws/glove/GL0001R
    """
    # 매니저를 통해 연결 수락 및 SYNC 메시지 전송
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        
        # 2. 장갑 활성 상태 검증 (보안 강화)
        is_active = await GloveService.verify_device_active(db, glove_id)
        if not is_active:
            print(f"[WS] 미등록 또는 비활성 장갑 연결 시도 차단: {glove_id}")
            await websocket.close(code=1008) # 1008: Policy Violation
            return
    
    await glove_manager.connect(websocket, glove_id)
    
    try:
        while True:
            # ESP32로부터 텍스트 데이터("타임스탬프,r,p,y,x,y,z,a,b") 수신 대기
            data = await websocket.receive_text()
            
            # 파싱 및 버퍼 저장 수행
            await glove_manager.process_raw_packet(glove_id, data)
            
    except WebSocketDisconnect:
        print(f"[WS] 장갑 {glove_id} 정상 연결 종료")
    except Exception as e:
        print(f"[WS] 장갑 {glove_id} 비정상 에러 발생: {e}")
    finally:
        # 무조건 실행되어 활성 커넥션을 안전하게 해제!
        glove_manager.disconnect(glove_id)

@router.post("/glove/{glove_id}/command", summary="장갑 전송 ON/OFF 제어")
async def send_command_to_glove(glove_id: str, command: str):
    """
    command: "START" 또는 "END"
    Flutter에서 녹화 버튼 & 번역 버튼을 누를 때 이 API를 호출합니다.
    """
    success = await glove_manager.send_command(glove_id, command)
    if success:
        return {"success": True, "msg": f"{command} 명령 전달 완료"}
    return {"success": False, "msg": "장갑이 연결되어 있지 않습니다."}

@router.get("/glove/{glove_id}/status", summary="장갑 실시간 연결 상태 확인")
async def check_glove_connection(glove_id: str):
    """
    태블릿에서 특정 장갑이 현재 백엔드 웹소켓에 정상적으로 연결되어 있는지 확인합니다.
    """
    is_connected = glove_id in glove_manager.active_connections
    return {
        "gloveId": glove_id, 
        "isConnected": is_connected
    }