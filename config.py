from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    APP_NAME: str = "MarketScope"
    DOMAIN: str = "marketscope.uz"
    ENV: str = "production"
    
    # Database
    DATABASE_URL: str = "sqlite:///./marketscope.db"
    
    # Gunicorn Settings
    GUNICORN_HOST: str = "0.0.0.0"
    GUNICORN_PORT: int = 8000
    GUNICORN_WORKERS: int = 4
    
    # API Settings
    OLX_API_URL: str = "https://www.olx.uz/api/v1/offers/"
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()
