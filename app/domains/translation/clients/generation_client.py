import httpx

class GenerationClient:
    @staticmethod
    async def generate_sign(text: str) -> dict:
        """
        AI 서버에 텍스트를 보내고, Unity 아바타용 Gloss 애니메이션 JSON을 받아옵니다.
        """
        # Gloss 생성 AI 서버의 주소 (포트 분리: 8002)
        url = "http://127.0.0.1:8002/api/generate-sign"
        
        async with httpx.AsyncClient(timeout=40.0) as client:
            try:
                response = await client.post(url, json={"text": text})
                response.raise_for_status()
                
                # AI 서버가 응답한 Unity JSON 반환
                return response.json()
                
            except httpx.RequestError as e:
                print(f"[Generation Client Error] 통신 실패: {e}")
                raise Exception("아바타 생성 AI 서버와 통신할 수 없습니다.")
            except httpx.HTTPStatusError as e:
                print(f"[Generation Client Error] 상태 코드 에러: {e.response.status_code}")
                raise Exception("아바타 생성 AI 서버 내부 에러가 발생했습니다.")