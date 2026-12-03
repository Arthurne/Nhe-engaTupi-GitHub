"""QuizController — Tela 2 (Quiz) — US02."""
from __future__ import annotations

from dataclasses import dataclass, field

from nheengatupi.domain.erros import (
    NumeroInvalido,
    QuizIncompleto,
    SemAlternativaSelecionada,
)
from nheengatupi.domain.models import Pergunta, Quiz, ResultadoQuiz, ResultadoResposta
from nheengatupi.services.aprendizagem_service import AprendizagemService


@dataclass
class QuizSessao:
    """Estado de uma tentativa de quiz. Vive só na sessão; não há conta nem dado pessoal (UE15)."""

    quiz: Quiz
    respostas: dict[str, str] = field(default_factory=dict)


class QuizController:
    def __init__(self, servico: AprendizagemService):
        self.servico = servico

    def iniciar(self, quiz_id: str) -> QuizSessao:
        return QuizSessao(quiz=self.servico.obter_quiz(quiz_id))

    def pergunta(self, sessao: QuizSessao, numero: int) -> Pergunta:
        if not 1 <= numero <= len(sessao.quiz.perguntas):
            raise NumeroInvalido(numero)
        return sessao.quiz.perguntas[numero - 1]

    def responder(
        self, sessao: QuizSessao, numero: int, alternativa_id: str | None
    ) -> ResultadoResposta:
        if not alternativa_id:
            raise SemAlternativaSelecionada()
        pergunta = self.pergunta(sessao, numero)
        resultado = self.servico.responder_quiz(sessao.quiz.id, pergunta.id, alternativa_id)
        sessao.respostas[pergunta.id] = alternativa_id
        return resultado

    def proxima_pendente(self, sessao: QuizSessao) -> int | None:
        for numero, pergunta in enumerate(sessao.quiz.perguntas, start=1):
            if pergunta.id not in sessao.respostas:
                return numero
        return None

    def resultado(self, sessao: QuizSessao) -> ResultadoQuiz:
        if self.proxima_pendente(sessao) is not None:
            raise QuizIncompleto()
        return self.servico.calcular_resultado(sessao.quiz.id, sessao.respostas)
