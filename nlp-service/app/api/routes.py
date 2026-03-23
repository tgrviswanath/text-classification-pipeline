from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.service import predict

router = APIRouter(prefix="/api/v1/nlp", tags=["classification"])


class TextInput(BaseModel):
    text: str


class BatchInput(BaseModel):
    texts: list[str]


class Top3Item(BaseModel):
    category: str
    score: float


class PredictResponse(BaseModel):
    category: str
    confidence: float
    top3: list[Top3Item]


@router.post("/classify", response_model=PredictResponse)
def classify(input: TextInput):
    try:
        return predict(input.text)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.post("/classify/batch", response_model=list[PredictResponse])
def classify_batch(input: BatchInput):
    try:
        return [predict(text) for text in input.texts]
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
