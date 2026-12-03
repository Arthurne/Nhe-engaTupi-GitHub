"""Progresso privado da sessão atual (US06). Não é enviado nem compartilhado (UE10)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ProgressoSessao:
    concluidas: list[str] = field(default_factory=list)

    def registrar_conclusao(self, licao_id: str) -> None:
        if licao_id not in self.concluidas:
            self.concluidas.append(licao_id)

    def ids(self) -> list[str]:
        return list(self.concluidas)
