"""US09 — Consultar dicionário Tupi-Português (serviço de conteúdo linguístico).

CA01: termo existente exibe significado e contexto/fonte.
CA02: sem resultado informa e permite nova consulta.
"""
from unittest.mock import create_autospec

import pytest

from nheengatupi.domain.models import EntradaDicionario
from nheengatupi.repositories.interfaces import DicionarioRepository
from nheengatupi.services.conteudo_service import ConteudoLinguisticoService


@pytest.fixture
def repo(entradas):
    r = create_autospec(DicionarioRepository, instance=True)
    r.listar_todas.return_value = entradas
    return r


@pytest.fixture
def servico(repo):
    return ConteudoLinguisticoService(repo)


def test_ca01_termo_existente_retorna_significado_contexto_e_fonte(servico):
    # GIVEN: dicionário carregado   WHEN: busca por termo existente
    r = servico.pesquisar("kuná")
    # THEN
    assert [e.id for e in r.entradas] == ["e3"]
    e = r.entradas[0]
    assert (e.significado, e.contexto, e.fonte) == ("significado 3", "contexto 3", "Fonte B")
    assert r.mensagem == ""


@pytest.mark.parametrize("consulta", ["KUNÁ", "kuna", "  Kuná  ", "KUNA"])
def test_busca_ignora_acentos_maiusculas_e_espacos(servico, consulta):
    assert [e.id for e in servico.pesquisar(consulta).entradas] == ["e3"]


def test_busca_encontra_por_variante(servico):
    # "tapa" é variante de "tapá": encontra e1 (exata) e e2 (prefixo)
    assert [e.id for e in servico.pesquisar("tapa").entradas][0] == "e1"


def test_resultados_ordenados_exato_prefixo_depois_contido(servico):
    # "tapa": e1 exato, e2 prefixo; "epa": só contido em e4
    assert [e.id for e in servico.pesquisar("tapa").entradas] == ["e1", "e2"]
    assert [e.id for e in servico.pesquisar("epa").entradas] == ["e4"]


def test_ca02_sem_resultado_informa_e_orienta_nova_consulta(servico):
    r = servico.pesquisar("inexistente")
    assert r.entradas == ()
    assert "Não encontramos resultados" in r.mensagem
    assert "inexistente" in r.mensagem
    assert "nova consulta" in r.mensagem.lower() or "tente" in r.mensagem.lower()


@pytest.mark.parametrize("vazio", ["", "   ", "\t"])
def test_termo_em_branco_pede_que_a_pessoa_digite(servico, vazio):
    r = servico.pesquisar(vazio)
    assert r.entradas == ()
    assert "Digite" in r.mensagem


def test_preserva_status_de_validacao_da_entrada(servico):
    assert servico.pesquisar("kuná").entradas[0].validacao == "validada"
    assert servico.pesquisar("xepa").entradas[0].validacao == "pendente"


def test_dicionario_vazio_nao_gera_erro(repo):
    repo.listar_todas.return_value = []
    r = ConteudoLinguisticoService(repo).pesquisar("qualquer")
    assert r.entradas == () and "Não encontramos resultados" in r.mensagem


@pytest.mark.parametrize("consulta", ["kai", "KAI", "ka’i", "ka'i"])
def test_busca_ignora_apostrofo(repo, consulta):
    repo.listar_todas.return_value = [EntradaDicionario("e9", "ka’i", "significado 9")]
    resultado = ConteudoLinguisticoService(repo).pesquisar(consulta)
    assert [e.id for e in resultado.entradas] == ["e9"]
