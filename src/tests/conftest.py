"""Fixtures compartilhadas (dados de teste neutros, sem conteúdo linguístico real)."""
import pytest

from nheengatupi.domain.models import Alternativa, Etapa, Licao, Pergunta, Quiz


@pytest.fixture
def licao_publicada():
    return Licao(
        id="l1",
        titulo="Lição de teste 1",
        descricao="Descrição da lição 1",
        etapas=(Etapa("Etapa A", "Conteúdo A"), Etapa("Etapa B", "Conteúdo B")),
        publicada=True,
    )


@pytest.fixture
def licao_rascunho():
    return Licao(
        id="l2",
        titulo="Lição em rascunho",
        descricao="Ainda não publicada",
        etapas=(Etapa("Etapa única", "Conteúdo"),),
        publicada=False,
    )


@pytest.fixture
def quiz():
    return Quiz(
        id="q1",
        licao_id="l1",
        titulo="Quiz da lição 1",
        perguntas=(
            Pergunta(
                id="p1",
                enunciado="Pergunta 1?",
                alternativas=(Alternativa("a", "Opção A"), Alternativa("b", "Opção B")),
                alternativa_correta_id="a",
                explicacao="A opção A é a correta porque sim.",
            ),
            Pergunta(
                id="p2",
                enunciado="Pergunta 2?",
                alternativas=(Alternativa("a", "Opção A"), Alternativa("b", "Opção B")),
                alternativa_correta_id="b",
                explicacao="A opção B é a correta porque sim.",
            ),
            Pergunta(
                id="p3",
                enunciado="Pergunta 3?",
                alternativas=(Alternativa("a", "Opção A"), Alternativa("b", "Opção B")),
                alternativa_correta_id="a",
                explicacao="A opção A é a correta porque sim.",
            ),
        ),
    )


@pytest.fixture
def licao_outra():
    return Licao(
        id="l3",
        titulo="Lição de teste 3",
        descricao="Outra lição publicada",
        etapas=(Etapa("Etapa única", "Conteúdo"),),
        publicada=True,
    )


@pytest.fixture
def entradas():
    """Entradas neutras (sem conteúdo linguístico real) para testar a busca e a revisão."""
    from nheengatupi.domain.models import EntradaDicionario, Variante

    return [
        EntradaDicionario("e1", "tapá", "significado 1", "contexto 1",
                          (Variante("tapa", "grafia alternativa"),), "Fonte A", "pendente", "l1"),
        EntradaDicionario("e2", "tapáia", "significado 2", "contexto 2", (), "Fonte A", "pendente", "l1"),
        EntradaDicionario("e3", "kuná", "significado 3", "contexto 3", (), "Fonte B", "validada", "l3"),
        EntradaDicionario("e4", "xepa", "significado 4", "contexto 4", (), "Fonte A", "pendente", None),
    ]
