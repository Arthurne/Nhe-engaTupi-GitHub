"""Instância centralizada de templates Jinja2 com variáveis globais seguras."""

from functools import lru_cache

from fastapi.templating import Jinja2Templates

from nheengatupi.core.config import get_settings


@lru_cache
def get_templates() -> Jinja2Templates:
    """Retorna motor Jinja2 com autoescape habilitado por padrão."""
    settings = get_settings()
    templates = Jinja2Templates(directory=str(settings.templates_dir))
    templates.env.globals["app_name"] = settings.app_name
    templates.env.globals["demo_mode_banner"] = settings.demo_mode_banner
    return templates
