"""Testes dos adaptadores de persistência (fonte de conteúdo em JSON)."""
import json

import pytest

from nheengatupi.domain.erros import ConteudoInvalido
from nheengatupi.repositories.json_repository import (
    JsonLicaoRepository,
    JsonQuizRepository,
)

CONTEUDO = {
    "licoes": [
        {
            "id": "l1",
            "titulo": "Lição 1",
            "descricao": "Desc",
            "publicada": True,
            "validacao": "pendente",
            "fonte": "Fonte X",
            "etapas": [{"titulo": "E1", "conteudo": "C1"}],
        },
        {
            "id": "l2",
            "titulo": "Lição 2",
            "descricao": "Desc",
            "publicada": False,
            "etapas": [{"titulo": "E1", "conteudo": "C1"}],
        },
    ],
    "quizzes": [
        {
            "id": "q1",
            "licao_id": "l1",
            "titulo": "Quiz 1",
            "perguntas": [
                {
                    "id": "p1",
                    "enunciado": "Qual?",
                    "alternativas": [
                        {"id": "a", "texto": "A"},
                        {"id": "b", "texto": "B"},
                    ],
                    "alternativa_correta_id": "a",
                    "explicacao": "Porque A.",
                }
            ],
        }
    ],
}


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "conteudo.json"
    caminho.write_text(json.dumps(CONTEUDO), encoding="utf-8")
    return caminho


def test_carrega_licoes_do_json(arquivo):
    repo = JsonLicaoRepository(arquivo)
    licoes = repo.listar_todas()
    assert [l.id for l in licoes] == ["l1", "l2"]
    assert licoes[0].etapas[0].titulo == "E1"
    assert licoes[0].fonte == "Fonte X"


def test_busca_licao_por_id(arquivo):
    repo = JsonLicaoRepository(arquivo)
    assert repo.buscar_por_id("l1").titulo == "Lição 1"
    assert repo.buscar_por_id("nao-existe") is None


def test_arquivo_ausente_resulta_em_lista_vazia(tmp_path):
    repo = JsonLicaoRepository(tmp_path / "nao-existe.json")
    assert repo.listar_todas() == []


def test_json_invalido_lanca_erro_claro(tmp_path):
    caminho = tmp_path / "quebrado.json"
    caminho.write_text("{ isto nao e json", encoding="utf-8")
    with pytest.raises(ConteudoInvalido):
        JsonLicaoRepository(caminho).listar_todas()


def test_carrega_quiz_por_id_e_por_licao(arquivo):
    repo = JsonQuizRepository(arquivo)
    por_id = repo.buscar_por_id("q1")
    assert por_id.perguntas[0].alternativa_correta_id == "a"
    assert repo.buscar_por_licao("l1").id == "q1"
    assert repo.buscar_por_licao("l2") is None
    assert repo.buscar_por_id("nao-existe") is None


# ------------------------------------------------------------ dicionário (US09)
def test_carrega_dicionario_com_variantes(tmp_path):
    from nheengatupi.repositories.json_repository import JsonDicionarioRepository

    caminho = tmp_path / "c.json"
    caminho.write_text(json.dumps({"dicionario": [
        {"id": "e1", "termo": "termo", "significado": "sig", "contexto": "ctx",
         "variantes": [{"forma": "var", "nota": "nota"}], "fonte": "F",
         "validacao": "pendente", "licao_id": "l1"},
        {"id": "e2", "termo": "outro", "significado": "sig2"},
    ]}), encoding="utf-8")
    entradas = JsonDicionarioRepository(caminho).listar_todas()
    assert [e.id for e in entradas] == ["e1", "e2"]
    assert entradas[0].variantes[0].forma == "var" and entradas[0].licao_id == "l1"
    assert entradas[1].variantes == () and entradas[1].licao_id is None
    assert entradas[1].validacao == "pendente"  # padrão seguro


def test_dicionario_ausente_resulta_em_lista_vazia(tmp_path):
    from nheengatupi.repositories.json_repository import JsonDicionarioRepository

    assert JsonDicionarioRepository(tmp_path / "x.json").listar_todas() == []


def test_conteudo_real_tem_entradas_ligadas_a_licoes_existentes():
    from nheengatupi.ui.fabrica import CONTEUDO_PADRAO
    from nheengatupi.repositories.json_repository import (
        JsonDicionarioRepository,
        JsonLicaoRepository,
    )

    entradas = JsonDicionarioRepository(CONTEUDO_PADRAO).listar_todas()
    licoes = {l.id for l in JsonLicaoRepository(CONTEUDO_PADRAO).listar_todas()}
    assert len(entradas) >= 8
    assert all(e.licao_id in licoes for e in entradas)
    assert all(e.fonte for e in entradas)  # UE21: toda entrada informa a fonte


# ------------------------------------------------------------ integridade do conteúdo real
def test_conteudo_real_tem_ids_unicos_no_dicionario():
    from nheengatupi.repositories.json_repository import JsonDicionarioRepository
    from nheengatupi.ui.fabrica import CONTEUDO_PADRAO

    ids = [e.id for e in JsonDicionarioRepository(CONTEUDO_PADRAO).listar_todas()]
    assert len(ids) == len(set(ids))


def test_conteudo_real_inclui_o_vocabulario_de_animais_da_equipe():
    from nheengatupi.repositories.json_repository import (
        JsonDicionarioRepository,
        JsonLicaoRepository,
        JsonQuizRepository,
    )
    from nheengatupi.ui.fabrica import CONTEUDO_PADRAO

    entradas = JsonDicionarioRepository(CONTEUDO_PADRAO).listar_todas()
    animais = [e for e in entradas if e.licao_id == "animais"]
    assert len(animais) == 24
    assert {"iaguareté", "ka’i", "tatu", "urubu"} <= {e.termo for e in animais}
    assert all(e.validacao == "pendente" for e in animais)  # lista da equipe, ainda sem validação
    assert JsonLicaoRepository(CONTEUDO_PADRAO).buscar_por_id("animais") is not None
    assert len(JsonQuizRepository(CONTEUDO_PADRAO).buscar_por_licao("animais").perguntas) >= 5


def test_conteudo_real_quizzes_tem_alternativa_correta_valida():
    from nheengatupi.repositories.json_repository import JsonQuizRepository, _FonteConteudo
    from nheengatupi.ui.fabrica import CONTEUDO_PADRAO

    for quiz in JsonQuizRepository(CONTEUDO_PADRAO)._todos():
        for pergunta in quiz.perguntas:
            ids = {a.id for a in pergunta.alternativas}
            assert pergunta.alternativa_correta_id in ids, (quiz.id, pergunta.id)
