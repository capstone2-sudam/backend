# app/domains/translation/clients/translation_client.py
import httpx
class TranslationClient:   
    @staticmethod
    async def predict_text(dtos: list) -> str:
        """
        AI 번역 모델 서버로 전처리된 키포인트 데이터를 보내고 텍스트를 받아옵니다.
        """
        url = "http://127.0.0.1:8001/api/translate"

        # Pydantic DTO 객체 리스트를 JSON 직렬화 가능한 Dict 리스트로 변환
        serialized_frames = [dto.model_dump(by_alias=False) for dto in dtos]
        payload = {"frames": serialized_frames}
        
        async with httpx.AsyncClient(timeout=40.0) as client: # 추론 시간을 고려해 타임아웃 넉넉히 부여
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status() # 200 OK가 아니면 예외 발생
                
                result_data = response.json()
                return result_data.get("translated_text", "번역 결과가 없습니다.")
                
            except httpx.RequestError as e:
                print(f"[AI Server Error] 통신 실패: {e}")
                return "AI 추론 서버와 통신할 수 없습니다."
            except httpx.HTTPStatusError as e:
                print(f"[AI Server Error] 상태 코드 에러: {e.response.status_code}")
                return "AI 추론 서버 내부 에러가 발생했습니다."