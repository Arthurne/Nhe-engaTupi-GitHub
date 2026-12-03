"""Testes unitários do Serviço de Aprendizagem.

US01 — Acessar lições básicas   (CA01 lição publicada, CA02 nenhuma lição)
US02 — Responder quizzes        (CA01 resposta correta, CA02 resposta incorreta)

Padrão: GIVEN (Arrange) / WHEN (Act) / THEN (Assert).
Repositórios são Mocks para isolar o serviço da persistência.
"""
from unittest.mock import create_autospec

import pytest

from nheengatupi.domain.erros import (
    AlternativaInvalida,
    LicaoNaoEncontrada,
    PerguntaNaoEncontrada,
    QuizNaoEncontrado,
)
from nheengatupi.repositories.interfaces import LicaoRepository, QuizRepository
from nheengatupi.services.aprendizagem_service import AprendizagemService


@pytest.fixture
def licao_repo():
    return create_autospec(LicaoRepository, instance=True)


@pytest.fixture
def quiz_repo():
    return create_autospec(QuizRepository, instance=True)


@pytest.fixture
def servico(licao_repo, quiz_repo):
    return AprendizagemService(licao_repo, quiz_repo)


# ------------------------------------------------------------------ US01
class TestUS01Licoes:
    def test_ca01_lista_apenas_licoes_publicadas(
        self, servico, licao_repo, licao_publicada, licao_rascunho
    ):
        # GIVEN
        licao_repo.listar_todas.return_value = [licao_publicada, licao_rascunho]
        # WHEN
        licoes = servico.listar_licoes()
        # THEN
        assert [l.id for l in licoes] == ["l1"]

    def test_ca01_obtem_conteudo_da_licao_publicada(
        self, servico, licao_repo, licao_publicada
    ):
        # GIVEN
        licao_repo.buscar_por_id.return_value = licao_publicada
        # WHEN
        licao = servico.obter_licao("l1")
        # THEN
        assert licao.titulo == "Lição de teste 1"
        assert len(licao.etapas) == 2

    def test_ca02_sem_licoes_retorna_lista_vazia_sem_erro(self, servico, licao_repo):
        # GIVEN
        licao_repo.listar_todas.return_value = []
        # WHEN
        licoes = servico.listar_licoes()
        # THEN
        assert licoes == []

    def test_licao_inexistente_lanca_erro_de_dominio(self, servico, licao_repo):
        # GIVEN
        licao_repo.buscar_por_id.return_value = None
        # WHEN / THEN
        with pytest.raises(LicaoNaoEncontrada):
            servico.obter_licao("nao-existe")

    def test_licao_nao_publicada_nao_pode_ser_aberta(
        self, servico, licao_repo, licao_rascunho
    ):
        # GIVEN
        licao_repo.buscar_por_id.return_value = licao_rascunho
        # WHEN / THEN
        with pytest.raises(LicaoNaoEncontrada):
            servico.obter_licao("l2")


# ------------------------------------------------------------------ US02
class TestUS02Quiz:
    def test_obtem_quiz_da_licao(self, servico, quiz_repo, quiz):
        # GIVEN
        quiz_repo.buscar_por_licao.return_value = quiz
        # WHEN
        resultado = servico.obter_quiz_da_licao("l1")
        # THEN
        assert resultado.id == "q1"

    def test_licao_sem_quiz_retorna_none(self, servico, quiz_repo):
        # GIVEN
        quiz_repo.buscar_por_licao.return_value = None
        # WHEN / THEN
        assert servico.obter_quiz_da_licao("l1") is None

    def test_quiz_inexistente_lanca_erro(self, servico, quiz_repo):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = None
        # WHEN / THEN
        with pytest.raises(QuizNaoEncontrado):
            servico.obter_quiz("nao-existe")

    def test_ca01_resposta_correta_informa_acerto_e_feedback(
        self, servico, quiz_repo, quiz
    ):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN
        r = servico.responder_quiz("q1", "p1", "a")
        # THEN
        assert r.correta is True
        assert "correta" in r.mensagem.lower()
        assert r.explicacao == "A opção A é a correta porque sim."

    def test_ca02_resposta_incorreta_e_respeitosa_com_explicacao_e_nova_tentativa(
        self, servico, quiz_repo, quiz
    ):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN
        r = servico.responder_quiz("q1", "p1", "b")
        # THEN
        assert r.correta is False
        assert r.explicacao  # UE20: sempre explica
        assert r.pode_tentar_novamente is True  # UE04: nova tentativa
        for termo in ("burro", "idiota", "errou feio", "péssimo", "fracasso"):
            assert termo not in r.mensagem.lower()  # UE04: sem humilhação

    def test_alternativa_inexistente_lanca_erro(self, servico, quiz_repo, quiz):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN / THEN
        with pytest.raises(AlternativaInvalida):
            servico.responder_quiz("q1", "p1", "z")

    def test_pergunta_inexistente_lanca_erro(self, servico, quiz_repo, quiz):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN / THEN
        with pytest.raises(PerguntaNaoEncontrada):
            servico.responder_quiz("q1", "p99", "a")

    def test_resultado_final_conta_acertos(self, servico, quiz_repo, quiz):
        # GIVEN: p1 certa, p2 errada, p3 certa
        quiz_repo.buscar_por_id.return_value = quiz
        respostas = {"p1": "a", "p2": "a", "p3": "a"}
        # WHEN
        r = servico.calcular_resultado("q1", respostas)
        # THEN
        assert (r.acertos, r.total) == (2, 3)
        assert "2 de 3" in r.mensagem

    def test_resultado_final_com_todas_certas(self, servico, quiz_repo, quiz):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN
        r = servico.calcular_resultado("q1", {"p1": "a", "p2": "b", "p3": "a"})
        # THEN
        assert (r.acertos, r.total) == (3, 3)

    def test_resultado_final_com_zero_acertos_nao_e_punitivo(
        self, servico, quiz_repo, quiz
    ):
        # GIVEN
        quiz_repo.buscar_por_id.return_value = quiz
        # WHEN
        r = servico.calcular_resultado("q1", {"p1": "b", "p2": "a", "p3": "b"})
        # THEN
        assert r.acertos == 0
        assert "refazer" in r.mensagem.lower()
