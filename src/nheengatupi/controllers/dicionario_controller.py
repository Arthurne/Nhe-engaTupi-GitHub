"""DicionarioController — Tela 5 (Dicionário) — US09."""
from __future__ import annotations

from nheengatupi.domain.models import ResultadoBusca
from nheengatupi.services.conteudo_service import ConteudoLinguisticoService


class DicionarioController:
    def __init__(self, servico: ConteudoLinguisticoService):
        self.servico = servico

    def pesquisar(self, termo: str) -> ResultadoBusca:
        return self.servico.pesquisar(termo)
