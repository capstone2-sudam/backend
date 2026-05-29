# app/domains/translation/clients/generation_client.py

class GenerationClient:
    @staticmethod
    async def generate_sign(text:str) -> dict:
        """
        AI 서버에 텍스트를 보내고, Unity 아바타용 Gloss 애니메이션 JSON을 받아옵니다.
        (현재는 AI 서버 응답을 흉내 내는 Mock 데이터 반환)
        """
        # TODO: 실제 AI 생성 서버 URL로 HTTP POST 요청을 보내는 로직 작성
        # 예: async with httpx.AsyncClient() as client:
        #         response = await client.post("AI_SERVER_URL", json={"text": text})
        #         return response.json()
        
        return {
            "success": True,
            "textContent": text,
            "SequenceSign": [
                {
                    "StartTime": 0.0,
                    "EndTime": 1.5,
                    "BlockType": "Gloss",
                    "BlockValue": "GREETING",
                    "BlockValueText": "안녕하세요",
                    "BlockExtraData": []
                },
                {
                    "StartTime": 1.5,
                    "EndTime": 3.0,
                    "BlockType": "Gloss",
                    "BlockValue": "WHERE",
                    "BlockValueText": "어디",
                    "BlockExtraData": []
                },
                {
                    "StartTime": 3.0,
                    "EndTime": 4.5,
                    "BlockType": "Gloss",
                    "BlockValue": "HURT",
                    "BlockValueText": "아프다",
                    "BlockExtraData": []
                }
            ]
        }