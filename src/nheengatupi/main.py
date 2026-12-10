"""Fábrica da aplicação FastAPI Nhe'engaTupi, middlewares de segurança e rotas iniciais."""

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.exceptions import register_exception_handlers
from nheengatupi.core.logging import configure_logging
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.audio.router import router as audio_router
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.auth.router import router as auth_router
from nheengatupi.modules.culture.router import router as culture_router
from nheengatupi.modules.curation.router import router as curation_router
from nheengatupi.modules.dictionary.router import router as dictionary_router
from nheengatupi.modules.gamification.router import router as gamification_router
from nheengatupi.modules.learning.router import router as learning_router
from nheengatupi.modules.offline.router import router as offline_router
from nheengatupi.modules.premium.router import router as premium_router
from nheengatupi.modules.progress.router import router as progress_router
from nheengatupi.modules.quizzes.router import router as quizzes_router
from nheengatupi.modules.tupi_dictionary.router import router as tupi_dictionary_router
from nheengatupi.modules.tupi_pedagogy.router import router as tupi_pedagogy_router


def create_app() -> FastAPI:
    """Cria e configura a instância principal da aplicação web Nhe'engaTupi."""
    settings = get_settings()
    configure_logging(debug=settings.debug)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs" if settings.debug else None,
        redoc_url=None,
    )

    templates = get_templates()
    register_exception_handlers(app, templates)

    if settings.static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "base-uri 'self'; "
            "object-src 'none'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "media-src 'self'; "
            "font-src 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'"
        )
        return response

    @app.get("/health", tags=["infra"])
    def health_check(db: Session = Depends(get_db)) -> JSONResponse:
        """Verifica disponibilidade da aplicação e conectividade com o banco de dados."""
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(
                {"status": "degraded", "database": "unavailable"},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return JSONResponse({"status": "ok", "database": "connected"})

    @app.get("/", response_class=HTMLResponse, tags=["web"])
    def home_page(
        request: Request,
        current_user: User | None = Depends(get_current_user_optional),
        app_settings: Settings = Depends(get_settings),
    ):
        """Página inicial acessível com navegação para áreas de aprendizagem e conta opcional."""
        csrf_token, needs_cookie = get_or_create_csrf_token(
            request,
            app_settings,
            user=current_user,
        )
        response = templates.TemplateResponse(
            request=request,
            name="home.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "account_deleted": request.query_params.get("account_deleted") == "1",
            },
        )
        if needs_cookie:
            set_csrf_cookie(response, csrf_token, app_settings)
        return response

    app.include_router(auth_router)
    app.include_router(curation_router)
    app.include_router(learning_router)
    app.include_router(quizzes_router)
    app.include_router(culture_router)
    app.include_router(audio_router)
    app.include_router(progress_router)
    app.include_router(dictionary_router)
    app.include_router(gamification_router)
    app.include_router(premium_router)
    app.include_router(offline_router)
    app.include_router(tupi_dictionary_router)
    app.include_router(tupi_pedagogy_router)
    return app


app = create_app()
