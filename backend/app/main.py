"""TreatyLedger FastAPI application."""

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes import router as api_router
from app.config.settings import get_settings

settings = get_settings()
app = FastAPI(title=settings.PROJECT_NAME, version="0.1.0")
register_exception_handlers(app)
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}
