"""Serviço de Progresso e Revisão — revisão de lições e palavras (US06)."""
from __future__ import annotations

from typing import Iterable

from nheengatupi.domain.models import ConteudoRevisao
from nheengatupi.repositories.interfaces import DicionarioRepository, LicaoRepository

MSG_REVISAO_VAZIA = "Ainda não há conteúdos para revisar. Conclua uma lição e ela aparecerá aqui."


class ProgressoRevisaoService:
    def __init__(self, licao_repo: LicaoRepository, dicionario_repo: DicionarioRepository):
        self.licao_repo = licao_repo
        self.dicionario_repo = dicionario_repo

    def montar_revisao(self, licoes_concluidas: Iterable[str]) -> ConteudoRevisao:
        concluidas = set(licoes_concluidas)
        licoes = [l for l in self.licao_repo.listar_todas() if l.publicada and l.id in concluidas]
        if not licoes:
            return ConteudoRevisao((), (), MSG_REVISAO_VAZIA)
        ids = [l.id for l in licoes]
        palavras = [e for e in self.dicionario_repo.listar_todas() if e.licao_id in ids]
        palavras.sort(key=lambda e: ids.index(e.licao_id))
        return ConteudoRevisao(tuple(licoes), tuple(palavras))
