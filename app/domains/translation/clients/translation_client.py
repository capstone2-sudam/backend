# app/domains/translation/clients/translation_client.py

class TranslationClient:   
    # 1. 수어 영상 -> 한국어 번역 (Sign-to-Text) Mocking
    @staticmethod
    async def predict_text(dtos: list) -> str:
        """
        AI 번역 모델 서버로 전처리된 키포인트 데이터를 보내고 텍스트를 받아옵니다.
        (현재는 AI 서버 응답을 흉내 내는 Mock 데이터 반환)
        """
        # TODO: 실제 AI 추론 서버 URL로 HTTP POST 요청을 보내는 로직 작성
        # 예: async with httpx.AsyncClient() as client:
        #         response = await client.post("AI_SERVER_URL/predict", json=dtos)
        #         return response.json().get("text")
        
        # 테스트를 위해 프레임 수에 따라 다른 응답을 주도록 설정
        if len(dtos) > 5:
            return "안녕하세요. 테스트 수어 번역 결과입니다. (프레임 5개 이상)"
        return "테스트 수어 번역 결과입니다."