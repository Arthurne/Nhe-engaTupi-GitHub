"""Interfaces de repositório (camada de Persistência e Infraestrutura)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from nheengatupi.domain.models import EntradaDicionario, Licao, Quiz


class LicaoRepository(ABC):
    @abstractmethod
    def listar_todas(self) -> list[Licao]: ...

    @abstractmethod
    def buscar_por_id(self, licao_id: str) -> Licao | None: ...


class QuizRepository(ABC):
    @abstractmethod
    def buscar_por_id(self, quiz_id: str) -> Quiz | None: ...

    @abstractmethod
    def buscar_por_licao(self, licao_id: str) -> Quiz | None: ...


class DicionarioRepository(ABC):
    @abstractmethod
    def listar_todas(self) -> list[EntradaDicionario]: ...
