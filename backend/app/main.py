"""TravelSphere FastAPI Application Entrypoint (all domain routers mounted)."""
import logging
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import (
    analytics,
    auth,
    automation,
    bookings,
    crm,
    destinations,
    documents,
    employees,
    enterprise,
    flights,
    hotel_analytics,
    hotels,
    itineraries,
    ml,
    organizations,
    reports,
    suppliers,
    system,
    tours,
    transport,
    finance,
)
from app.core.config import settings
from app.core.database import Base, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.rate_limit import RateLimitMiddleware, SlidingWindowRateLimiter
import app.models  # noqa: F401 - register all ORM models

configure_logging(debug=settings.DEBUG)
logger = logging.getLogger("travelsphere.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        version=settings.APP_VERSION,
        description=(
            "Enterprise Travel, Tourism, Booking and Business Intelligence Management Platform. "
            "Development/sandbox inventory and payment adapters are explicitly marked is_sandbox=true."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(
        RateLimitMiddleware,
        limiter=SlidingWindowRateLimiter(max_requests=settings.RATE_LIMIT_PER_MINUTE, window_seconds=60),
    )

    @app.middleware("http")
    async def request_and_security_headers(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    register_exception_handlers(app)

    prefix = settings.API_V1_PREFIX
    for r in (
        auth.router,
        organizations.router,
        destinations.router,
        hotels.router,
        hotel_analytics.router,
        flights.router,
        transport.router,
        tours.router,
        bookings.router,
        itineraries.router,
        crm.router,
        suppliers.router,
        finance.router,
        documents.router,
        employees.router,
        enterprise.router,
        analytics.router,
        reports.router,
        ml.router,
        automation.router,
        system.router,
    ):
        app.include_router(r, prefix=prefix)

    @app.get("/health", tags=["System"])
    def health_check():
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
            "sandbox_adapters": {
                "payment": settings.PAYMENT_PROVIDER,
                "email": settings.EMAIL_PROVIDER,
                "flight": settings.FLIGHT_PROVIDER,
                "map": settings.MAP_PROVIDER,
                "weather": settings.WEATHER_PROVIDER,
            },
        }

    @app.get(f"{prefix}/meta", tags=["System"])
    def api_metadata():
        return {
            "name": settings.APP_NAME,
            "api_version": "v1",
            "app_version": settings.APP_VERSION,
            "data_notice": "Sandbox/synthetic inventory records are marked with is_sandbox=true.",
        }

    return app


app = create_app()
