"""Rotas HTTP para banco de questões e execução de quizzes (US02 / UE04 / UE20)."""

import uuid

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    require_roles,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.modules.quizzes.dependencies import get_quiz_service
from nheengatupi.modules.quizzes.schemas import QuizAnswerInput, QuizQuestionDraftInput
from nheengatupi.modules.quizzes.service import QuizService
from nheengatupi.shared.enums import UserRole

router = APIRouter(tags=["quizzes"])


def _parse_optional_uuid(raw_value: str | None) -> uuid.UUID | None:
    if not raw_value:
        return None
    try:
        return uuid.UUID(raw_value)
    except ValueError:
        return None


@router.get("/quizzes", response_class=HTMLResponse)
def list_quizzes_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    quiz_service: QuizService = Depends(get_quiz_service),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Lista quizzes disponíveis vinculados às lições publicadas."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    lessons_with_quizzes = quiz_service.list_available_quizzes()
    has_premium = PremiumService(db).user_has_premium_access(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="quizzes/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "lessons": lessons_with_quizzes,
            "has_premium": has_premium,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/lessons/{slug}/quiz", response_class=HTMLResponse)
def quiz_page(
    request: Request,
    slug: str,
    q: int = Query(default=1, ge=1),
    state: str = Query(default=""),
    new: int = Query(default=0),
    current_user: User | None = Depends(get_current_user_optional),
    quiz_service: QuizService = Depends(get_quiz_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe enunciado e alternativas da questão atual do quiz (US02)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    quiz_run = quiz_service.start_or_resume_quiz(
        slug,
        question_num=q,
        state_token=state,
        new_attempt=new == 1,
        user=current_user,
    )
    response = templates.TemplateResponse(
        request=request,
        name="quizzes/quiz.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "quiz_run": quiz_run,
            "feedback": None,
            "draft_created": request.query_params.get("draft_created") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/lessons/{slug}/quiz/manage/new", response_class=HTMLResponse)
def new_quiz_question_page(
    request: Request,
    slug: str,
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
):
    """Formulário para curadores cadastrarem nova questão em Rascunho."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="quizzes/new_question.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "lesson_slug": slug,
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/lessons/{slug}/quiz/manage/new", response_class=HTMLResponse)
def create_quiz_question_submit(
    request: Request,
    slug: str,
    prompt: str = Form(...),
    explanation_text: str = Form(...),
    correct_option: str = Form(...),
    distractor_1: str = Form(...),
    distractor_2: str | None = Form(default=None),
    source_reference: str = Form(...),
    usage_context: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    quiz_service: QuizService = Depends(get_quiz_service),
):
    """Cria questão de quiz em Rascunho vinculada à lição."""
    templates = get_templates()
    try:
        payload = QuizQuestionDraftInput(
            prompt=prompt,
            explanation_text=explanation_text,
            correct_option=correct_option,
            distractor_1=distractor_1,
            distractor_2=distractor_2,
            source_reference=source_reference,
            usage_context=usage_context,
        )
        quiz_service.create_draft_question(slug, payload)
    except ValidationError as exc:
        msg = exc.errors()[0].get("msg", "Verifique os campos da questão.")
        return templates.TemplateResponse(
            request=request,
            name="quizzes/new_question.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "lesson_slug": slug,
                "error": msg,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    return RedirectResponse(
        url=f"/lessons/{slug}/quiz?draft_created=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/lessons/{slug}/quiz/answer", response_class=HTMLResponse)
def submit_quiz_answer(
    request: Request,
    slug: str,
    question_id: uuid.UUID = Form(...),
    option_id: uuid.UUID = Form(...),
    quiz_state: str = Form(default=""),
    attempt_id: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User | None = Depends(get_current_user_optional),
    quiz_service: QuizService = Depends(get_quiz_service),
):
    """Valida resposta enviada no backend e retorna feedback explicativo e respeitoso."""
    templates = get_templates()
    payload = QuizAnswerInput(
        question_id=question_id,
        option_id=option_id,
        quiz_state=quiz_state,
        attempt_id=_parse_optional_uuid(attempt_id),
    )
    feedback = quiz_service.submit_answer(slug, payload, user=current_user)

    if request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request=request,
            name="quizzes/_quiz_feedback.html",
            context={
                "feedback": feedback,
                "csrf_token": csrf_token,
            },
        )

    quiz_run = quiz_service.start_or_resume_quiz(
        slug,
        question_num=feedback.current_index,
        state_token=feedback.state_token,
        user=current_user,
    )
    return templates.TemplateResponse(
        request=request,
        name="quizzes/quiz.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "quiz_run": quiz_run,
            "feedback": feedback,
            "draft_created": False,
        },
    )


@router.post("/lessons/{slug}/quiz/complete", response_class=HTMLResponse)
def complete_quiz_route(
    request: Request,
    slug: str,
    quiz_state: str = Form(default=""),
    attempt_id: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User | None = Depends(get_current_user_optional),
    quiz_service: QuizService = Depends(get_quiz_service),
):
    """Finaliza quiz calculando pontuação exclusivamente no backend."""
    templates = get_templates()
    summary = quiz_service.complete_quiz(
        slug,
        state_token=quiz_state,
        attempt_id=_parse_optional_uuid(attempt_id),
        user=current_user,
    )
    return templates.TemplateResponse(
        request=request,
        name="quizzes/result.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "summary": summary,
        },
    )
