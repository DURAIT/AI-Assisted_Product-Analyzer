from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    serpapi_key: str = ""
    data_dir: str = "data"
    cors_origins: str = "http://localhost:5173"

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir)
        p = p if p.is_absolute() else BACKEND_DIR / p
        (p / "exports").mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()

PLATFORMS_BY_CATEGORY = {
    "product": ["amazon", "flipkart", "google"],
    "food": ["zomato", "swiggy"],
    "grocery": ["google", "zepto", "blinkit", "swiggy", "amazon", "flipkart"],
    "medicine": ["pharmeasy", "1mg", "apollo", "amazon", "google"],
    "dress": ["myntra", "ajio", "amazon", "flipkart", "google"],
}
ALL_PLATFORMS = ["amazon", "flipkart", "google", "zomato", "swiggy", "zepto", "blinkit",
                 "pharmeasy", "1mg", "apollo", "myntra", "ajio"]
