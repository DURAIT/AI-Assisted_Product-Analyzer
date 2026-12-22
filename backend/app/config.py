from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    serpapi_key: str = ""
    data_dir: str = "data"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8092,http://127.0.0.1:8092"

    @property
    def cors_origin_list(self) -> list[str]:
        configured = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        native = ["capacitor://localhost", "https://localhost", "http://localhost"]
        merged: list[str] = []
        for origin in configured + native:
            if origin not in merged:
                merged.append(origin)
        return merged

    database_url: str = "sqlite:///" + str(BACKEND_DIR / "data" / "reviewlens.db")
    jwt_secret: str = "change-me-reviewlens-dev-secret"
    jwt_expire_minutes: int = 60 * 24 * 7
    seed_on_startup: bool = False

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True
    auth_dev_expose_otp: bool = False

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir)
        p = p if p.is_absolute() else BACKEND_DIR / p
        (p / "exports").mkdir(parents=True, exist_ok=True)
        return p

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_user and self.smtp_password)


settings = Settings()

PLATFORMS_BY_CATEGORY = {
    "product": ["amazon", "flipkart", "google"],
    "food": ["zomato", "swiggy"],
    "grocery": ["zepto", "blinkit", "swiggy", "amazon", "flipkart", "google"],
    "medicine": ["pharmeasy", "1mg", "apollo", "amazon", "google"],
    "dress": ["myntra", "ajio", "amazon", "flipkart", "google"],
}
ALL_PLATFORMS = ["amazon", "flipkart", "google", "zomato", "swiggy", "zepto", "blinkit",
                 "pharmeasy", "1mg", "apollo", "myntra", "ajio"]
