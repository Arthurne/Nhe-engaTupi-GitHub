"""RevisaoController — Tela 4 (Revisão) — US06."""
from __future__ import annotations

from nheengatupi.controllers.progresso_sessao import ProgressoSessao
from nheengatupi.domain.models import ConteudoRevisao
from nheengatupi.services.progresso_revisao_service import ProgressoRevisaoService


class RevisaoController:
    def __init__(self, servico: ProgressoRevisaoService):
        self.servico = servico

    def montar(self, progresso: ProgressoSessao) -> ConteudoRevisao:
        return self.servico.montar_revisao(progresso.ids())
