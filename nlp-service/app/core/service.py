import pickle
import os
from app.core.preprocess import clean_text
from app.core.config import settings

_model = None
_vectorizer = None
_label_encoder = None


def get_model():
    global _model, _vectorizer, _label_encoder
    if _model is None:
        if not os.path.exists(settings.MODEL_PATH):
            raise FileNotFoundError(
                "Model not found. Run: python train.py inside nlp-service/"
            )
        _model = pickle.load(open(settings.MODEL_PATH, "rb"))
        _vectorizer = pickle.load(open(settings.VECTORIZER_PATH, "rb"))
        _label_encoder = pickle.load(open(settings.LABEL_ENCODER_PATH, "rb"))
    return _model, _vectorizer, _label_encoder


def predict(text: str) -> dict:
    model, vectorizer, label_encoder = get_model()
    cleaned = clean_text(text)
    vec = vectorizer.transform([cleaned])
    label_idx = model.predict(vec)[0]
    label = label_encoder.inverse_transform([label_idx])[0]
    proba = model.predict_proba(vec)[0]
    confidence = round(float(max(proba)) * 100, 2)

    # top 3 categories with scores
    top3_idx = proba.argsort()[-3:][::-1]
    top3 = [
        {
            "category": label_encoder.inverse_transform([i])[0],
            "score": round(float(proba[i]) * 100, 2),
        }
        for i in top3_idx
    ]
    return {"category": label, "confidence": confidence, "top3": top3}
