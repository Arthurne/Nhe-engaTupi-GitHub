"""US06 — Revisar palavras e lições anteriores (serviço de progresso e revisão).

CA01: lição concluída pode ser reaberta (listada na revisão).
CA02: histórico vazio informa que não há conteúdos para revisar.
"""
from unittest.mock import create_autospec

import pytest

from nheengatupi.repositories.interfaces import DicionarioRepository, LicaoRepository
from nheengatupi.services.progresso_revisao_service import ProgressoRevisaoService


@pytest.fixture
def servico(licao_publicada, licao_rascunho, licao_outra, entradas):
    licoes = create_autospec(LicaoRepository, instance=True)
    licoes.listar_todas.return_value = [licao_publicada, licao_rascunho, licao_outra]
    dic = create_autospec(DicionarioRepository, instance=True)
    dic.listar_todas.return_value = entradas
    return ProgressoRevisaoService(licoes, dic)


def test_ca02_historico_vazio_informa_que_nao_ha_conteudos(servico):
    r = servico.montar_revisao([])
    assert r.vazio is True
    assert r.licoes == () and r.palavras == ()
    assert "não há conteúdos para revisar" in r.mensagem.lower()


def test_ca01_licao_concluida_aparece_com_suas_palavras(servico):
    r = servico.montar_revisao(["l1"])
    assert [l.id for l in r.licoes] == ["l1"]
    assert [p.id for p in r.palavras] == ["e1", "e2"]  # só as palavras da lição l1
    assert r.vazio is False and r.mensagem == ""


def test_ignora_ids_desconhecidos(servico):
    r = servico.montar_revisao(["nao-existe"])
    assert r.vazio is True


def test_licao_nao_publicada_nao_entra_na_revisao(servico):
    assert servico.montar_revisao(["l2"]).vazio is True


def test_mantem_ordem_do_catalogo_independente_da_ordem_de_conclusao(servico):
    r = servico.montar_revisao(["l3", "l1"])
    assert [l.id for l in r.licoes] == ["l1", "l3"]
    assert [p.id for p in r.palavras] == ["e1", "e2", "e3"]


def test_licao_sem_palavras_registradas_nao_e_historico_vazio(servico, entradas):
    servico.dicionario_repo.listar_todas.return_value = [e for e in entradas if e.licao_id != "l1"]
    r = servico.montar_revisao(["l1"])
    assert r.vazio is False and r.palavras == ()


def test_conclusoes_repetidas_nao_duplicam_resultados(servico):
    r = servico.montar_revisao(["l1", "l1", "l1"])
    assert [l.id for l in r.licoes] == ["l1"]
