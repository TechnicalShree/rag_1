from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "google/gemini-2.5-flash"
    SERPAPI_API_KEY: str = ""
    OPENWEATHER_API_KEY: str = ""
    ALLOWED_ORIGINS: str = "http://localhost:3000"
    FAISS_INDEX_PATH: str = "./faiss_index"
    EVAL_LOG_PATH: str = "./logs/ragas_eval.jsonl"
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
