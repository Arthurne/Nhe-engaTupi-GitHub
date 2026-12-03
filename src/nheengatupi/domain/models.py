"""Modelos de domínio — Aprendizagem e prática (US01 e US02)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Etapa:
    titulo: str
    conteudo: str


@dataclass(frozen=True)
class Licao:
    id: str
    titulo: str
    descricao: str
    etapas: tuple[Etapa, ...]
    publicada: bool = True
    # Transparência sobre a validação do conteúdo (UE06, UE21, UE25).
    validacao: str = "pendente"
    fonte: str = ""


@dataclass(frozen=True)
class Alternativa:
    id: str
    texto: str


@dataclass(frozen=True)
class Pergunta:
    id: str
    enunciado: str
    alternativas: tuple[Alternativa, ...]
    alternativa_correta_id: str
    explicacao: str


@dataclass(frozen=True)
class Quiz:
    id: str
    licao_id: str
    titulo: str
    perguntas: tuple[Pergunta, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ResultadoResposta:
    correta: bool
    mensagem: str
    explicacao: str
    pode_tentar_novamente: bool


@dataclass(frozen=True)
class ResultadoQuiz:
    acertos: int
    total: int
    mensagem: str


@dataclass(frozen=True)
class Variante:
    forma: str
    nota: str = ""


@dataclass(frozen=True)
class EntradaDicionario:
    id: str
    termo: str
    significado: str
    contexto: str = ""
    variantes: tuple[Variante, ...] = ()
    fonte: str = ""
    validacao: str = "pendente"
    licao_id: str | None = None


@dataclass(frozen=True)
class ResultadoBusca:
    termo: str
    entradas: tuple[EntradaDicionario, ...]
    mensagem: str = ""


@dataclass(frozen=True)
class ConteudoRevisao:
    licoes: tuple[Licao, ...]
    palavras: tuple[EntradaDicionario, ...]
    mensagem: str = ""

    @property
    def vazio(self) -> bool:
        return not self.licoes
