from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.service import classify_text, classify_batch
import httpx

router = APIRouter(prefix="/api/v1", tags=["classification"])


class TextInput(BaseModel):
    text: str


class BatchInput(BaseModel):
    texts: list[str]


@router.post("/classify")
async def classify(input: TextInput):
    try:
        return await classify_text(input.text)
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="NLP service unavailable")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/classify/batch")
async def classify_batch_endpoint(input: BatchInput):
    try:
        return await classify_batch(input.texts)
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="NLP service unavailable")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
