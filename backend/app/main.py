from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.inventory import router as inventory_router
from app.api.routes.ml import router as ml_router
from app.api.routes.products import router as products_router
from app.api.routes.pricing import router as pricing_router
from app.api.routes.negotiations import router as negotiations_router
from app.api.routes.analytics import router as analytics_router
from app.core.config import get_settings
from app.db.session import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema tables on application startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "AI-assisted dynamic pricing and safe bulk negotiation for near-expiry inventory."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(products_router)
    application.include_router(inventory_router)
    application.include_router(dashboard_router)
    application.include_router(ml_router)
    application.include_router(pricing_router)
    application.include_router(negotiations_router)
    application.include_router(analytics_router)
    return application


app = create_app()
