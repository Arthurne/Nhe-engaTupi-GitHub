"""Serviço de regras de negócio para quizzes educativos com correção no backend (US02)."""

import base64
import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.models import Lesson
from nheengatupi.modules.learning.repository import LearningRepository
from nheengatupi.modules.learning.service import LearningService
from nheengatupi.modules.progress.service import ProgressService
from nheengatupi.modules.quizzes.models import (
    QuizAttempt,
    QuizAttemptStatus,
    QuizOption,
    QuizQuestion,
)
from nheengatupi.modules.quizzes.repository import QuizRepository
from nheengatupi.modules.quizzes.schemas import QuizAnswerInput, QuizQuestionDraftInput


@dataclass(frozen=True)
class QuizRunView:
    """Estado atual da execução de um quiz por questão."""

    lesson: Lesson
    questions: list[QuizQuestion]
    active_question: QuizQuestion | None
    current_index: int
    total_questions: int
    state_token: str
    attempt_id: uuid.UUID | None
    attempt_number: int | None
    previous_attempts: list[QuizAttempt]
    next_question_num: int | None


@dataclass(frozen=True)
class QuizAnswerFeedback:
    """Retorno imediato respeitoso e explicativo para resposta submetida (UE04, UE20)."""

    lesson: Lesson
    question: QuizQuestion
    selected_option: QuizOption
    is_correct: bool
    headline: str
    respectful_message: str
    explanation_text: str
    state_token: str
    attempt_id: uuid.UUID | None
    current_index: int
    total_questions: int
    next_question_num: int | None


@dataclass(frozen=True)
class QuizSummaryResult:
    """Resultado final do quiz calculado exclusivamente no backend."""

    lesson: Lesson
    total_questions: int
    correct_answers: int
    score_percent: int
    attempt_number: int | None
    headline: str
    encouragement_message: str
    saved_to_account: bool


class QuizService:
    """Orquestra banco de questões, múltiplas tentativas, correção no backend e resultado."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._settings = settings
        self._repo = QuizRepository(db)
        self._learning_service = LearningService(db=db, settings=settings)
        self._progress_service = ProgressService(db=db, settings=settings)

    def list_available_quizzes(self) -> list[Lesson]:
        """Lista lições publicadas que possuem questões validadas."""
        return self._repo.list_lessons_with_public_quizzes(
            include_demo=self._settings.enable_demo_content
        )

    def start_or_resume_quiz(
        self,
        slug: str,
        *,
        question_num: int = 1,
        state_token: str = "",
        new_attempt: bool = False,
        user: User | None = None,
    ) -> QuizRunView:
        """Inicia nova tentativa ou retoma tentativa ativa no backend."""
        lesson_detail = self._learning_service.get_lesson_detail(
            slug,
            step_num=1,
            user=user,
            record_visit=False,
        )
        lesson = lesson_detail.lesson
        questions = self._repo.list_public_questions_for_lesson(
            lesson.id,
            include_demo=self._settings.enable_demo_content,
        )
        total = len(questions)
        answers_map = self._decode_state(state_token, lesson.id) if state_token else {}
        encoded = self._encode_state(lesson.id, answers_map)

        previous_attempts: list[QuizAttempt] = []
        attempt_id: uuid.UUID | None = None
        attempt_number: int | None = None

        if user is not None:
            previous_attempts = self._repo.list_user_attempts_for_lesson(
                user_id=user.id,
                lesson_id=lesson.id,
            )
            if total > 0:
                attempt = None if new_attempt else self._repo.get_active_attempt(
                    user_id=user.id,
                    lesson_id=lesson.id,
                )
                if attempt is None:
                    attempt = self._repo.create_attempt(
                        user_id=user.id,
                        lesson_id=lesson.id,
                        total_questions=total,
                    )
                    self._db.commit()
                attempt_id = attempt.id
                attempt_number = attempt.attempt_number

        if total == 0:
            return QuizRunView(
                lesson=lesson,
                questions=[],
                active_question=None,
                current_index=0,
                total_questions=0,
                state_token=encoded,
                attempt_id=attempt_id,
                attempt_number=attempt_number,
                previous_attempts=previous_attempts,
                next_question_num=None,
            )

        bounded = min(max(question_num, 1), total)
        next_num = bounded + 1 if bounded < total else None
        return QuizRunView(
            lesson=lesson,
            questions=questions,
            active_question=questions[bounded - 1],
            current_index=bounded,
            total_questions=total,
            state_token=encoded,
            attempt_id=attempt_id,
            attempt_number=attempt_number,
            previous_attempts=previous_attempts,
            next_question_num=next_num,
        )

    def submit_answer(
        self,
        slug: str,
        payload: QuizAnswerInput,
        *,
        user: User | None = None,
    ) -> QuizAnswerFeedback:
        """Avalia alternativa no backend, persiste se autenticado e retorna explicação."""
        lesson_detail = self._learning_service.get_lesson_detail(
            slug,
            step_num=1,
            user=user,
            record_visit=False,
        )
        lesson = lesson_detail.lesson
        questions = self._repo.list_public_questions_for_lesson(
            lesson.id,
            include_demo=self._settings.enable_demo_content,
        )
        if not questions:
            raise NotFoundError("Este quiz não possui questões publicadas no momento.")

        question_index = next(
            (idx for idx, q in enumerate(questions, start=1) if q.id == payload.question_id),
            None,
        )
        if question_index is None:
            raise NotFoundError("Questão não encontrada para esta lição.")

        question = questions[question_index - 1]
        selected_option = next(
            (opt for opt in question.options if opt.id == payload.option_id),
            None,
        )
        if selected_option is None:
            raise ValidationDomainError("A alternativa selecionada não pertence a esta questão.")

        attempt_id: uuid.UUID | None = None
        if user is not None:
            attempt = None
            if payload.attempt_id is not None:
                attempt = self._repo.get_attempt_for_user(
                    attempt_id=payload.attempt_id,
                    user_id=user.id,
                    lesson_id=lesson.id,
                )
                if attempt is None:
                    raise ValidationDomainError("Tentativa de quiz inválida para esta lição.")
                if attempt.status != QuizAttemptStatus.IN_PROGRESS:
                    raise ConflictError(
                        "Esta tentativa de quiz já foi concluída e não pode ser alterada."
                    )
            if attempt is None:
                attempt = self._repo.get_active_attempt(user_id=user.id, lesson_id=lesson.id)
            if attempt is None:
                attempt = self._repo.create_attempt(
                    user_id=user.id,
                    lesson_id=lesson.id,
                    total_questions=len(questions),
                )
            self._repo.upsert_answer_record(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_option_id=selected_option.id,
                is_correct=selected_option.is_correct,
            )
            self._db.commit()
            attempt_id = attempt.id

        answers_map = (
            self._decode_state(payload.quiz_state, lesson.id) if payload.quiz_state else {}
        )
        answers_map[str(question.id)] = selected_option.is_correct
        new_state = self._encode_state(lesson.id, answers_map)

        if selected_option.is_correct:
            headline = "Resposta correta!"
            respectful_message = (
                "Muito bem! Você associou corretamente o conteúdo apresentado na lição."
            )
        else:
            headline = "Ainda não é esta alternativa — continue praticando"
            respectful_message = (
                "Errar faz parte do aprendizado. Confira a explicação abaixo e, se quiser, "
                "tente novamente antes de avançar."
            )

        total = len(questions)
        next_num = question_index + 1 if question_index < total else None

        return QuizAnswerFeedback(
            lesson=lesson,
            question=question,
            selected_option=selected_option,
            is_correct=selected_option.is_correct,
            headline=headline,
            respectful_message=respectful_message,
            explanation_text=question.explanation_text,
            state_token=new_state,
            attempt_id=attempt_id,
            current_index=question_index,
            total_questions=total,
            next_question_num=next_num,
        )

    def complete_quiz(
        self,
        slug: str,
        *,
        state_token: str,
        attempt_id: uuid.UUID | None = None,
        user: User | None = None,
    ) -> QuizSummaryResult:
        """Calcula pontuação exclusivamente no backend e registra tentativa/histórico."""
        lesson_detail = self._learning_service.get_lesson_detail(
            slug,
            step_num=1,
            user=user,
            record_visit=False,
        )
        lesson = lesson_detail.lesson
        questions = self._repo.list_public_questions_for_lesson(
            lesson.id,
            include_demo=self._settings.enable_demo_content,
        )
        if not questions:
            raise NotFoundError("Este quiz não possui questões publicadas no momento.")

        total_questions = len(questions)
        valid_q_ids = {q.id for q in questions}
        saved_to_account = False
        attempt_number: int | None = None

        if user is not None:
            attempt = None
            if attempt_id is not None:
                attempt = self._repo.get_attempt_for_user(
                    attempt_id=attempt_id,
                    user_id=user.id,
                    lesson_id=lesson.id,
                )
                if attempt is None:
                    raise ValidationDomainError("Tentativa de quiz inválida para esta lição.")
                if attempt.status != QuizAttemptStatus.IN_PROGRESS:
                    raise ConflictError(
                        "Esta tentativa de quiz já foi concluída anteriormente."
                    )
            if attempt is None:
                attempt = self._repo.get_active_attempt(user_id=user.id, lesson_id=lesson.id)
            if attempt is None:
                attempt = self._repo.create_attempt(
                    user_id=user.id,
                    lesson_id=lesson.id,
                    total_questions=total_questions,
                )

            # Pontuação calculada estritamente pelos registros validados no banco
            correct_answers = sum(
                1
                for ans in attempt.answers
                if ans.is_correct and ans.question_id in valid_q_ids
            )
            score_percent = round(correct_answers * 100 / total_questions)
            self._repo.finalize_attempt(
                attempt,
                total_questions=total_questions,
                correct_answers=correct_answers,
                score_percent=score_percent,
            )
            self._progress_service.record_quiz_completion_event(
                user_id=user.id,
                lesson_id=lesson.id,
                lesson_title=lesson.title,
                correct_answers=correct_answers,
                total_questions=total_questions,
                attempt_number=attempt.attempt_number,
                attempt_id=attempt.id,
            )
            self._db.commit()
            saved_to_account = True
            attempt_number = attempt.attempt_number
        else:
            answers_map = self._decode_state(state_token, lesson.id) if state_token else {}
            correct_answers = sum(1 for q in questions if answers_map.get(str(q.id)) is True)
            score_percent = round(correct_answers * 100 / total_questions)

        if correct_answers == total_questions:
            headline = "Quiz concluído!"
            encouragement = (
                "Você respondeu corretamente a todas as questões desta prática. "
                "Lembre-se de que praticar e revisar regularmente fortalece o aprendizado."
            )
        else:
            headline = "Quiz concluído — bom esforço de prática!"
            encouragement = (
                "Cada tentativa ajuda a fixar melhor as palavras e seus contextos. "
                "Você pode revisar a lição ou refazer este quiz quando desejar."
            )

        return QuizSummaryResult(
            lesson=lesson,
            total_questions=total_questions,
            correct_answers=correct_answers,
            score_percent=score_percent,
            attempt_number=attempt_number,
            headline=headline,
            encouragement_message=encouragement,
            saved_to_account=saved_to_account,
        )

    def create_draft_question(self, slug: str, payload: QuizQuestionDraftInput) -> QuizQuestion:
        """Cadastra questão de quiz em estado Rascunho para revisão editorial."""
        lesson = LearningRepository(self._db).get_by_slug_any_status(slug)
        if lesson is None:
            raise NotFoundError("A lição solicitada não foi encontrada.")
        options: list[tuple[str, bool]] = [
            (payload.correct_option, True),
            (payload.distractor_1, False),
        ]
        if payload.distractor_2 and payload.distractor_2.strip():
            options.append((payload.distractor_2.strip(), False))
        question = self._repo.create_draft_question(
            lesson_id=lesson.id,
            prompt=payload.prompt,
            explanation_text=payload.explanation_text,
            options=options,
            source_reference=payload.source_reference,
            usage_context=payload.usage_context,
        )
        self._db.commit()
        return question

    def _encode_state(self, lesson_id: uuid.UUID, answers: dict[str, bool]) -> str:
        payload_dict = {"lesson_id": str(lesson_id), "answers": answers}
        raw = json.dumps(payload_dict, separators=(",", ":"), sort_keys=True).encode()
        b64 = base64.urlsafe_b64encode(raw).decode("ascii")
        sig = hmac.new(
            self._settings.secret_key.encode("utf-8"),
            b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        return f"{b64}.{sig}"

    def _decode_state(self, token: str, expected_lesson_id: uuid.UUID) -> dict[str, bool]:
        if not token or "." not in token:
            return {}
        b64, sig = token.split(".", 1)
        expected_sig = hmac.new(
            self._settings.secret_key.encode("utf-8"),
            b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            raise ValidationDomainError("O estado do quiz é inválido. Reinicie a atividade.")
        try:
            data = json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValidationDomainError("Não foi possível ler o estado do quiz.") from exc

        if data.get("lesson_id") != str(expected_lesson_id):
            return {}
        raw_answers = data.get("answers", {})
        if not isinstance(raw_answers, dict):
            return {}
        return {str(k): bool(v) for k, v in raw_answers.items()}
