"""Adaptadores de persistência que leem a fonte de conteúdo em JSON."""
from __future__ import annotations

import json
from pathlib import Path

from nheengatupi.domain.erros import ConteudoInvalido
from nheengatupi.domain.models import (
    Alternativa,
    EntradaDicionario,
    Etapa,
    Licao,
    Pergunta,
    Quiz,
    Variante,
)
from nheengatupi.repositories.interfaces import (
    DicionarioRepository,
    LicaoRepository,
    QuizRepository,
)


class _FonteConteudo:
    """Lê o arquivo JSON de conteúdo. Arquivo ausente equivale a conteúdo vazio."""

    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)

    def ler(self) -> dict:
        if not self.caminho.exists():
            return {}
        try:
            return json.loads(self.caminho.read_text(encoding="utf-8"))
        except json.JSONDecodeError as erro:
            raise ConteudoInvalido(f"Conteúdo inválido em {self.caminho}: {erro}") from erro


def _para_licao(dado: dict) -> Licao:
    return Licao(
        id=dado["id"],
        titulo=dado["titulo"],
        descricao=dado.get("descricao", ""),
        etapas=tuple(Etapa(e["titulo"], e["conteudo"]) for e in dado["etapas"]),
        publicada=dado.get("publicada", True),
        validacao=dado.get("validacao", "pendente"),
        fonte=dado.get("fonte", ""),
    )


def _para_pergunta(dado: dict) -> Pergunta:
    return Pergunta(
        id=dado["id"],
        enunciado=dado["enunciado"],
        alternativas=tuple(Alternativa(a["id"], a["texto"]) for a in dado["alternativas"]),
        alternativa_correta_id=dado["alternativa_correta_id"],
        explicacao=dado["explicacao"],
    )


def _para_quiz(dado: dict) -> Quiz:
    return Quiz(
        id=dado["id"],
        licao_id=dado["licao_id"],
        titulo=dado["titulo"],
        perguntas=tuple(_para_pergunta(p) for p in dado["perguntas"]),
    )


def _para_entrada(dado: dict) -> EntradaDicionario:
    return EntradaDicionario(
        id=dado["id"],
        termo=dado["termo"],
        significado=dado["significado"],
        contexto=dado.get("contexto", ""),
        variantes=tuple(Variante(v["forma"], v.get("nota", "")) for v in dado.get("variantes", [])),
        fonte=dado.get("fonte", ""),
        validacao=dado.get("validacao", "pendente"),
        licao_id=dado.get("licao_id"),
    )


class JsonLicaoRepository(LicaoRepository):
    def __init__(self, caminho: Path):
        self._fonte = _FonteConteudo(caminho)

    def listar_todas(self) -> list[Licao]:
        return [_para_licao(l) for l in self._fonte.ler().get("licoes", [])]

    def buscar_por_id(self, licao_id: str) -> Licao | None:
        return next((l for l in self.listar_todas() if l.id == licao_id), None)


class JsonQuizRepository(QuizRepository):
    def __init__(self, caminho: Path):
        self._fonte = _FonteConteudo(caminho)

    def _todos(self) -> list[Quiz]:
        return [_para_quiz(q) for q in self._fonte.ler().get("quizzes", [])]

    def buscar_por_id(self, quiz_id: str) -> Quiz | None:
        return next((q for q in self._todos() if q.id == quiz_id), None)

    def buscar_por_licao(self, licao_id: str) -> Quiz | None:
        return next((q for q in self._todos() if q.licao_id == licao_id), None)


class JsonDicionarioRepository(DicionarioRepository):
    def __init__(self, caminho: Path):
        self._fonte = _FonteConteudo(caminho)

    def listar_todas(self) -> list[EntradaDicionario]:
        return [_para_entrada(e) for e in self._fonte.ler().get("dicionario", [])]
