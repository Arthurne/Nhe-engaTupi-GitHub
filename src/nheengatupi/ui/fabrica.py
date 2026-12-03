"""Montagem das dependências (serviços, repositórios e controladores)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from nheengatupi.controllers.dicionario_controller import DicionarioController
from nheengatupi.controllers.licao_controller import LicaoController
from nheengatupi.controllers.quiz_controller import QuizController
from nheengatupi.controllers.revisao_controller import RevisaoController
from nheengatupi.repositories.json_repository import (
    JsonDicionarioRepository,
    JsonLicaoRepository,
    JsonQuizRepository,
)
from nheengatupi.services.aprendizagem_service import AprendizagemService
from nheengatupi.services.conteudo_service import ConteudoLinguisticoService
from nheengatupi.services.progresso_revisao_service import ProgressoRevisaoService

CONTEUDO_PADRAO = Path(__file__).resolve().parents[1] / "data" / "conteudo.json"


@dataclass(frozen=True)
class Controllers:
    licao: LicaoController
    quiz: QuizController
    dicionario: DicionarioController
    revisao: RevisaoController


def criar_controllers(caminho: Path | str | None = None) -> Controllers:
    """O caminho do conteúdo pode vir da variável NHEENGATUPI_CONTEUDO (útil em testes)."""
    caminho = Path(caminho or os.environ.get("NHEENGATUPI_CONTEUDO") or CONTEUDO_PADRAO)
    licoes, quizzes, dicionario = (
        JsonLicaoRepository(caminho),
        JsonQuizRepository(caminho),
        JsonDicionarioRepository(caminho),
    )
    aprendizagem = AprendizagemService(licoes, quizzes)
    return Controllers(
        licao=LicaoController(aprendizagem),
        quiz=QuizController(aprendizagem),
        dicionario=DicionarioController(ConteudoLinguisticoService(dicionario)),
        revisao=RevisaoController(ProgressoRevisaoService(licoes, dicionario)),
    )
