"""LicaoController — Tela 1 (Início e lições) — US01."""
from __future__ import annotations

from nheengatupi.controllers.progresso_sessao import ProgressoSessao
from nheengatupi.domain.erros import NumeroInvalido
from nheengatupi.domain.models import Etapa, Licao, Quiz
from nheengatupi.services.aprendizagem_service import AprendizagemService

MENSAGEM_SEM_LICOES = (
    "Não há lições disponíveis no momento. "
    "Volte mais tarde: novas lições serão publicadas em breve."
)


class LicaoController:
    def __init__(self, servico: AprendizagemService):
        self.servico = servico

    def listar(self) -> list[Licao]:
        return self.servico.listar_licoes()

    def abrir(self, licao_id: str) -> Licao:
        return self.servico.obter_licao(licao_id)

    def obter_etapa(self, licao: Licao, numero: int) -> Etapa:
        if not 1 <= numero <= len(licao.etapas):
            raise NumeroInvalido(numero)
        return licao.etapas[numero - 1]

    def quiz_ao_final(self, licao: Licao, numero: int) -> Quiz | None:
        if numero != len(licao.etapas):
            return None
        return self.servico.obter_quiz_da_licao(licao.id)

    def concluir_se_ultima(self, licao: Licao, numero: int, progresso: ProgressoSessao) -> bool:
        if numero != len(licao.etapas):
            return False
        progresso.registrar_conclusao(licao.id)
        return True
