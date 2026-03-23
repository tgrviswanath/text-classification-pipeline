from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SERVICE_NAME: str = "NLP Text Classification Service"
    SERVICE_VERSION: str = "1.0.0"
    SERVICE_PORT: int = 8001
    MODEL_PATH: str = "models/model.pkl"
    VECTORIZER_PATH: str = "models/vectorizer.pkl"
    LABEL_ENCODER_PATH: str = "models/label_encoder.pkl"

    class Config:
        env_file = ".env"


settings = Settings()
