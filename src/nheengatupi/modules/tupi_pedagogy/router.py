"""Rotas HTTP aditivas para as 10 Lições de Tupi Antigo e os 20 Quizzes."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import ValidationDomainError
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.tupi_pedagogy.service import (
    evaluate_tupi_quiz_answer,
    get_tupi_lesson,
    list_tupi_lessons,
    list_tupi_quizzes,
)

router = APIRouter(tags=["tupi-pedagogy"])


@router.get("/licoes", response_class=HTMLResponse)
def tupi_lessons_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe as 10 lições temáticas de Tupi Antigo baseadas no vocabulário Potiguara."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    lessons, source_note = list_tupi_lessons()

    response = templates.TemplateResponse(
        request=request,
        name="tupi_pedagogy/lessons.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "lessons": lessons,
            "source_note": source_note,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/licoes/{lesson_number}", response_class=HTMLResponse)
def tupi_lesson_detail_page(
    request: Request,
    lesson_number: int,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe uma lição específica (1 a 10) com navegação entre lições."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    _, source_note = list_tupi_lessons()
    lesson, prev_num, next_num = get_tupi_lesson(lesson_number)

    response = templates.TemplateResponse(
        request=request,
        name="tupi_pedagogy/lesson_detail.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "lesson": lesson,
            "prev_num": prev_num,
            "next_num": next_num,
            "source_note": source_note,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/quizzes-tupi", response_class=HTMLResponse)
def tupi_quizzes_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe as 20 questões de múltipla escolha de Tupi Antigo para prática."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    quizzes, source_note = list_tupi_quizzes()

    response = templates.TemplateResponse(
        request=request,
        name="tupi_pedagogy/quizzes.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "quizzes": quizzes,
            "source_note": source_note,
            "feedback_by_number": {},
            "selected_by_number": {},
            "error_by_number": {},
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/quizzes-tupi/{quiz_number}/check", response_class=HTMLResponse)
def check_tupi_quiz_answer(
    request: Request,
    quiz_number: int,
    selected_option: str = Form(default=""),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Verifica a opção escolhida pelo usuário e exibe a explicação fiel à fonte."""
    templates = get_templates()
    quizzes, source_note = list_tupi_quizzes()

    feedback = None
    error_message: str | None = None
    try:
        feedback = evaluate_tupi_quiz_answer(quiz_number, selected_option)
        status_code = status.HTTP_200_OK
    except ValidationDomainError as exc:
        error_message = exc.message
        status_code = exc.status_code

    if request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request=request,
            name="tupi_pedagogy/_quiz_feedback.html",
            context={
                "feedback": feedback,
                "error_message": error_message,
            },
            status_code=status_code,
        )

    return templates.TemplateResponse(
        request=request,
        name="tupi_pedagogy/quizzes.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "quizzes": quizzes,
            "source_note": source_note,
            "feedback_by_number": {quiz_number: feedback} if feedback else {},
            "selected_by_number": {quiz_number: selected_option},
            "error_by_number": {quiz_number: error_message} if error_message else {},
        },
        status_code=status_code,
    )
