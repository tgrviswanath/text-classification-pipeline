import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "nlp-service"))

from fastapi.testclient import TestClient
from app.main import app
from app.core.preprocess import clean_text

client = TestClient(app)


def test_clean_text_removes_stopwords():
    result = clean_text("the company is doing very well in the market")
    assert "the" not in result.split()
    assert "is" not in result.split()


def test_clean_text_lemmatizes():
    result = clean_text("running players scored goals")
    assert "run" in result or "running" in result


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_classify_single():
    res = client.post("/api/v1/nlp/classify", json={
        "text": "Apple releases new iPhone with advanced AI chip technology"
    })
    assert res.status_code == 200
    data = res.json()
    assert "category" in data
    assert "confidence" in data
    assert "top3" in data
    assert len(data["top3"]) == 3
    assert data["category"] in ["World", "Sports", "Business", "Technology"]


def test_classify_batch():
    res = client.post("/api/v1/nlp/classify/batch", json={
        "texts": [
            "The stock market reached new highs today",
            "The team won the championship after a thrilling match"
        ]
    })
    assert res.status_code == 200
    assert len(res.json()) == 2
