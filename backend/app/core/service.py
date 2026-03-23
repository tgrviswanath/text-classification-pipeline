import httpx
from app.core.config import settings

NLP_URL = settings.NLP_SERVICE_URL


async def classify_text(text: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{NLP_URL}/api/v1/nlp/classify",
            json={"text": text},
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()


async def classify_batch(texts: list[str]) -> list[dict]:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{NLP_URL}/api/v1/nlp/classify/batch",
            json={"texts": texts},
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()
