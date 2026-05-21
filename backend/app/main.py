import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    account,
    admin,
    articles,
    auth,
    billing,
    calendar as calendar_api,
    eyecatch,
    faq,
    seo,
    wp_sites,
)
from app.api import settings as settings_api
from app.config import settings
from app.services.scheduler_service import shutdown_scheduler, start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("blog_saas")


app = FastAPI(
    title="Quickpost API",
    description="Quickpost: AI で記事を生成し WordPress に投稿する SaaS のバックエンド",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("DB error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Database error"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/", tags=["health"])
def root():
    return {"service": "quickpost", "status": "ok", "env": settings.ENVIRONMENT}


@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}


app.include_router(auth.router)
app.include_router(articles.router)
app.include_router(settings_api.router)
app.include_router(seo.router)
app.include_router(admin.router)
app.include_router(faq.router)
app.include_router(wp_sites.router)
app.include_router(calendar_api.router)
app.include_router(eyecatch.router)
app.include_router(account.router)
app.include_router(billing.router)

# アップロードされたアイキャッチを静的配信
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount(
    "/uploads",
    StaticFiles(directory=settings.UPLOAD_DIR),
    name="uploads",
)


@app.on_event("startup")
def _on_startup() -> None:
    start_scheduler()


@app.on_event("shutdown")
def _on_shutdown() -> None:
    shutdown_scheduler()
