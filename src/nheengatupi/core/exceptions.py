"""Exceções de domínio e tratadores HTTP seguros para a aplicação."""

import html
import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

logger = logging.getLogger("nheengatupi.errors")


class DomainError(Exception):
    """Erro base de regra de negócio sem exposição de detalhes internos."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    default_message: str = "Não foi possível concluir a operação solicitada."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class AuthenticationError(DomainError):
    """Falha de autenticação ou sessão inválida/expirada."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = "Credenciais inválidas ou sessão expirada."


class AuthorizationError(DomainError):
    """Acesso negado a recurso privado ou restrito."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = "Você não tem permissão para acessar este recurso."


class CsrfError(DomainError):
    """Token CSRF ausente ou inválido."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = (
        "A verificação de segurança do formulário expirou. "
        "Recarregue a página e tente novamente."
    )


class NotFoundError(DomainError):
    """Recurso solicitado não encontrado ou indisponível."""

    status_code = status.HTTP_404_NOT_FOUND
    default_message = "O conteúdo solicitado não foi encontrado."


class ConflictError(DomainError):
    """Conflito de unicidade ou estado inválido."""

    status_code = status.HTTP_409_CONFLICT
    default_message = "Já existe um registro com os dados informados."


class ValidationDomainError(DomainError):
    """Violação de invariante ou validação de domínio."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    default_message = "Os dados informados não atendem às regras do sistema."


def register_exception_handlers(app: FastAPI, templates: Jinja2Templates) -> None:
    """Registra tratadores que exibem mensagens compreensíveis sem vazar stack traces."""

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        accept = request.headers.get("accept", "")
        if "application/json" in accept and "text/html" not in accept:
            return JSONResponse({"detail": exc.message}, status_code=exc.status_code)
        if request.headers.get("HX-Request") == "true":
            escaped = html.escape(exc.message)
            return HTMLResponse(
                f'<div class="alert alert-error" role="alert">{escaped}</div>',
                status_code=exc.status_code,
            )
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "status_code": exc.status_code,
                "error_message": exc.message,
                "current_user": getattr(request.state, "current_user", None),
                "csrf_token": "",
            },
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request,
        exc: Exception,
    ) -> HTMLResponse | JSONResponse:
        logger.exception("Erro inesperado ao processar %s %s", request.method, request.url.path)
        accept = request.headers.get("accept", "")
        safe_message = "Ocorreu um erro interno inesperado. Tente novamente em instantes."
        if "application/json" in accept and "text/html" not in accept:
            return JSONResponse({"detail": safe_message}, status_code=500)
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "status_code": 500,
                "error_message": safe_message,
                "current_user": getattr(request.state, "current_user", None),
                "csrf_token": "",
            },
            status_code=500,
        )
