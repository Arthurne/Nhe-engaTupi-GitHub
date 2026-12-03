"""Serviço de Aprendizagem — lições (US01) e quizzes (US02)."""
from __future__ import annotations

from typing import Mapping

from nheengatupi.domain.erros import (
    AlternativaInvalida,
    LicaoNaoEncontrada,
    PerguntaNaoEncontrada,
    QuizNaoEncontrado,
)
from nheengatupi.domain.models import (
    Licao,
    Pergunta,
    Quiz,
    ResultadoQuiz,
    ResultadoResposta,
)
from nheengatupi.repositories.interfaces import LicaoRepository, QuizRepository

# Mensagens centralizadas: feedback sempre respeitoso (UE04) e com explicação (UE20).
MSG_ACERTO = "Resposta correta! Muito bem."
MSG_ERRO = (
    "Ainda não foi dessa vez, e tudo bem: errar faz parte de aprender. "
    "Veja a explicação e, se quiser, tente novamente."
)
MSG_RESULTADO_COMPLETO = "Ótimo trabalho!"
MSG_RESULTADO_PARCIAL = "Você pode rever a lição e refazer o quiz quando quiser."


class AprendizagemService:
    def __init__(self, licao_repo: LicaoRepository, quiz_repo: QuizRepository):
        self.licao_repo = licao_repo
        self.quiz_repo = quiz_repo

    # ---- US01
    def listar_licoes(self) -> list[Licao]:
        return [licao for licao in self.licao_repo.listar_todas() if licao.publicada]

    def obter_licao(self, licao_id: str) -> Licao:
        licao = self.licao_repo.buscar_por_id(licao_id)
        if licao is None or not licao.publicada:
            raise LicaoNaoEncontrada(licao_id)
        return licao

    # ---- US02
    def obter_quiz(self, quiz_id: str) -> Quiz:
        quiz = self.quiz_repo.buscar_por_id(quiz_id)
        if quiz is None:
            raise QuizNaoEncontrado(quiz_id)
        return quiz

    def obter_quiz_da_licao(self, licao_id: str) -> Quiz | None:
        return self.quiz_repo.buscar_por_licao(licao_id)

    def responder_quiz(
        self, quiz_id: str, pergunta_id: str, alternativa_id: str
    ) -> ResultadoResposta:
        pergunta = self._obter_pergunta(self.obter_quiz(quiz_id), pergunta_id)
        if alternativa_id not in {a.id for a in pergunta.alternativas}:
            raise AlternativaInvalida(alternativa_id)

        if alternativa_id == pergunta.alternativa_correta_id:
            return ResultadoResposta(True, MSG_ACERTO, pergunta.explicacao, False)
        return ResultadoResposta(False, MSG_ERRO, pergunta.explicacao, True)

    def calcular_resultado(
        self, quiz_id: str, respostas: Mapping[str, str]
    ) -> ResultadoQuiz:
        quiz = self.obter_quiz(quiz_id)
        total = len(quiz.perguntas)
        acertos = sum(
            1 for p in quiz.perguntas if respostas.get(p.id) == p.alternativa_correta_id
        )
        complemento = MSG_RESULTADO_COMPLETO if acertos == total else MSG_RESULTADO_PARCIAL
        return ResultadoQuiz(
            acertos, total, f"Você acertou {acertos} de {total} perguntas. {complemento}"
        )

    @staticmethod
    def _obter_pergunta(quiz: Quiz, pergunta_id: str) -> Pergunta:
        pergunta = next((p for p in quiz.perguntas if p.id == pergunta_id), None)
        if pergunta is None:
            raise PerguntaNaoEncontrada(pergunta_id)
        return pergunta
