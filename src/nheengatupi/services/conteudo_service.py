"""Serviço de Conteúdo Linguístico e Cultural — dicionário Tupi-Português (US09)."""
from __future__ import annotations

import unicodedata

from nheengatupi.domain.models import EntradaDicionario, ResultadoBusca
from nheengatupi.repositories.interfaces import DicionarioRepository

MSG_DIGITE = "Digite uma palavra em Tupi para pesquisar."
MSG_SEM_RESULTADO = (
    "Não encontramos resultados para “{termo}”. Confira a grafia ou faça uma nova consulta "
    "com outra palavra em Tupi. Esta busca procura palavras em Tupi."
)


APOSTROFOS = "’'ʼ`´"


def _normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e sem apóstrofos (ex.: “Ka’i” e “kai” se equivalem)."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    sem_apostrofo = "".join(c for c in sem_acento if c not in APOSTROFOS)
    return " ".join(sem_apostrofo.casefold().split())


# Pontuação de relevância: menor é melhor (exata, depois prefixo, depois trecho).
EXATA, PREFIXO, TRECHO = 0, 1, 2


def _pontuar(consulta: str, entrada: EntradaDicionario) -> int | None:
    """Melhor pontuação entre o termo e suas variantes; None se não houver correspondência."""
    formas = [_normalizar(entrada.termo)] + [_normalizar(v.forma) for v in entrada.variantes]
    pontos = []
    for forma in formas:
        if forma == consulta:
            pontos.append(EXATA)
        elif forma.startswith(consulta):
            pontos.append(PREFIXO)
        elif consulta in forma:
            pontos.append(TRECHO)
    return min(pontos) if pontos else None


class ConteudoLinguisticoService:
    def __init__(self, dicionario_repo: DicionarioRepository):
        self.dicionario_repo = dicionario_repo

    def pesquisar(self, termo: str) -> ResultadoBusca:
        consulta = _normalizar(termo)
        if not consulta:
            return ResultadoBusca(termo, (), MSG_DIGITE)

        pontuadas = [(_pontuar(consulta, e), e) for e in self.dicionario_repo.listar_todas()]
        achadas = sorted(
            ((pontos, e) for pontos, e in pontuadas if pontos is not None),
            key=lambda par: (par[0], _normalizar(par[1].termo)),
        )
        if not achadas:
            return ResultadoBusca(termo, (), MSG_SEM_RESULTADO.format(termo=termo.strip()))
        return ResultadoBusca(termo, tuple(e for _, e in achadas))
