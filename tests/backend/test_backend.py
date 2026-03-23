import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

MOCK_RESPONSE = {
    "category": "Technology",
    "confidence": 91.5,
    "top3": [
        {"category": "Technology", "score": 91.5},
        {"category": "Business", "score": 6.2},
        {"category": "World", "score": 1.8},
    ]
}


def test_health():
    res = client.get("/health")
    assert res.status_code == 200


@patch("app.core.service.classify_text", new_callable=AsyncMock, return_value=MOCK_RESPONSE)
def test_classify_single(mock_classify):
    res = client.post("/api/v1/classify", json={"text": "Apple releases new AI chip"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "Technology"
    assert data["confidence"] == 91.5


@patch("app.core.service.classify_batch", new_callable=AsyncMock,
       return_value=[MOCK_RESPONSE, MOCK_RESPONSE])
def test_classify_batch(mock_batch):
    res = client.post("/api/v1/classify/batch", json={
        "texts": ["Apple AI chip", "Stock market news"]
    })
    assert res.status_code == 200
    assert len(res.json()) == 2
