"""Application settings — planned scaffolding only.

All tech choices: Recommended — pending final approval.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    API_V1_STR: str = "/v1"
    PROJECT_NAME: str = "TreatyLedger"

    class Config:
        env_file = ".env"


settings = Settings()
