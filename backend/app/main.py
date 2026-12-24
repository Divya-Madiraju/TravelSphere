import logging
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging

configure_logging(debug=settings.DEBUG)
logger = logging.getLogger("travelsphere.api")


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
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        return response

    register_exception_handlers(app)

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

    @app.get(f"{settings.API_V1_PREFIX}/meta", tags=["System"])
    def api_metadata():
        return {
            "name": settings.APP_NAME,
            "api_version": "v1",
            "app_version": settings.APP_VERSION,
            "data_notice": "Sandbox/synthetic inventory records are marked with is_sandbox=true.",
        }

    return app


app = create_app()
