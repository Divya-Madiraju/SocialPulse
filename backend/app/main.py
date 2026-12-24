"""SocialPulse FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.v1 import (
    admin,
    auth,
    brands,
    campaigns_alerts,
    dashboard_reports,
    data_ingestion,
    health,
    ml_safety,
    nlp,
    trends,
)
from backend.app.core.config import get_settings
from backend.app.core.database import SessionLocal, init_db
from backend.app.core.exceptions import SocialPulseError
from backend.app.core.logging import configure_logging
from backend.app.middleware.http import RateLimitMiddleware, RequestContextMiddleware
from backend.app.repositories.identity import IdentityRepository


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(level=settings.log_level, use_json=settings.log_json)
    init_db()
    with SessionLocal() as db:
        IdentityRepository(db).ensure_default_roles()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SocialPulse API",
        description="Enterprise Social Media Analytics, Trend Intelligence & Sentiment Analysis Platform",
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_requests_per_minute)

    @app.exception_handler(SocialPulseError)
    async def _domain_error_handler(_request: Request, exc: SocialPulseError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    prefix = settings.api_v1_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(admin.orgs_router, prefix=prefix)
    app.include_router(admin.users_router, prefix=prefix)
    app.include_router(admin.roles_router, prefix=prefix)
    app.include_router(admin.audit_router, prefix=prefix)
    app.include_router(data_ingestion.sources_router, prefix=prefix)
    app.include_router(data_ingestion.imports_router, prefix=prefix)
    app.include_router(data_ingestion.jobs_router, prefix=prefix)
    app.include_router(data_ingestion.content_router, prefix=prefix)
    app.include_router(data_ingestion.retention_router, prefix=prefix)
    app.include_router(nlp.nlp_router, prefix=prefix)
    app.include_router(nlp.sentiment_router, prefix=prefix)
    app.include_router(nlp.emotion_router, prefix=prefix)
    app.include_router(nlp.keyword_router, prefix=prefix)
    app.include_router(nlp.hashtag_router, prefix=prefix)
    app.include_router(nlp.entity_router, prefix=prefix)
    app.include_router(nlp.summary_router, prefix=prefix)
    app.include_router(trends.trends_router, prefix=prefix)
    app.include_router(trends.topics_router, prefix=prefix)
    app.include_router(trends.viral_router, prefix=prefix)
    app.include_router(brands.brands_router, prefix=prefix)
    app.include_router(brands.competitors_router, prefix=prefix)
    app.include_router(campaigns_alerts.campaigns_router, prefix=prefix)
    app.include_router(campaigns_alerts.engagement_router, prefix=prefix)
    app.include_router(campaigns_alerts.audience_router, prefix=prefix)
    app.include_router(campaigns_alerts.alerts_router, prefix=prefix)
    app.include_router(ml_safety.models_router, prefix=prefix)
    app.include_router(ml_safety.ml_intel_router, prefix=prefix)
    app.include_router(dashboard_reports.dashboard_router, prefix=prefix)
    app.include_router(dashboard_reports.kpis_router, prefix=prefix)
    app.include_router(dashboard_reports.reports_router, prefix=prefix)
    app.include_router(dashboard_reports.quality_router, prefix=prefix)

    @app.get("/", tags=["Root"])
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/api/docs",
            "health": f"{prefix}/health",
        }

    return app


app = create_app()
