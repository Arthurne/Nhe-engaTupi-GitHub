"""Testes unitários dos controladores (camada de Apresentação, Python puro).

Padrão GIVEN / WHEN / THEN. O serviço é substituído por Mock.
"""
from unittest.mock import create_autospec

import pytest

from nheengatupi.controllers.licao_controller import LicaoController
from nheengatupi.controllers.quiz_controller import QuizController
from nheengatupi.domain.erros import (
    AlternativaInvalida,
    LicaoNaoEncontrada,
    NumeroInvalido,
    QuizIncompleto,
    QuizNaoEncontrado,
    SemAlternativaSelecionada,
)
from nheengatupi.domain.models import ResultadoQuiz, ResultadoResposta
from nheengatupi.services.aprendizagem_service import AprendizagemService


@pytest.fixture
def servico():
    return create_autospec(AprendizagemService, instance=True)


# ------------------------------------------------------------------ US01
class TestLicaoController:
    def test_listar_delega_ao_servico(self, servico, licao_publicada):
        servico.listar_licoes.return_value = [licao_publicada]
        assert LicaoController(servico).listar() == [licao_publicada]

    def test_listar_sem_licoes_retorna_lista_vazia(self, servico):
        servico.listar_licoes.return_value = []
        assert LicaoController(servico).listar() == []

    def test_abrir_licao_existente(self, servico, licao_publicada):
        servico.obter_licao.return_value = licao_publicada
        assert LicaoController(servico).abrir("l1").id == "l1"

    def test_abrir_licao_inexistente_propaga_erro(self, servico):
        servico.obter_licao.side_effect = LicaoNaoEncontrada("x")
        with pytest.raises(LicaoNaoEncontrada):
            LicaoController(servico).abrir("x")

    @pytest.mark.parametrize("numero,titulo", [(1, "Etapa A"), (2, "Etapa B")])
    def test_obter_etapa_valida(self, servico, licao_publicada, numero, titulo):
        assert LicaoController(servico).obter_etapa(licao_publicada, numero).titulo == titulo

    @pytest.mark.parametrize("numero", [0, 3, -1])
    def test_obter_etapa_fora_do_intervalo(self, servico, licao_publicada, numero):
        with pytest.raises(NumeroInvalido):
            LicaoController(servico).obter_etapa(licao_publicada, numero)

    def test_quiz_so_aparece_na_ultima_etapa(self, servico, licao_publicada, quiz):
        servico.obter_quiz_da_licao.return_value = quiz
        ctrl = LicaoController(servico)
        assert ctrl.quiz_ao_final(licao_publicada, 1) is None
        assert ctrl.quiz_ao_final(licao_publicada, 2).id == "q1"

    def test_ultima_etapa_sem_quiz_retorna_none(self, servico, licao_publicada):
        servico.obter_quiz_da_licao.return_value = None
        assert LicaoController(servico).quiz_ao_final(licao_publicada, 2) is None


# ------------------------------------------------------------------ US02
@pytest.fixture
def quiz_ctrl(servico, quiz):
    servico.obter_quiz.return_value = quiz
    return QuizController(servico)


def _resposta(correta):
    return ResultadoResposta(correta, "msg", "explicação", not correta)


class TestQuizController:
    def test_iniciar_cria_sessao_vazia(self, quiz_ctrl):
        sessao = quiz_ctrl.iniciar("q1")
        assert sessao.quiz.id == "q1" and sessao.respostas == {}

    def test_iniciar_quiz_inexistente_propaga_erro(self, servico):
        servico.obter_quiz.side_effect = QuizNaoEncontrado("x")
        with pytest.raises(QuizNaoEncontrado):
            QuizController(servico).iniciar("x")

    def test_pergunta_por_numero(self, quiz_ctrl):
        sessao = quiz_ctrl.iniciar("q1")
        assert quiz_ctrl.pergunta(sessao, 2).id == "p2"

    @pytest.mark.parametrize("numero", [0, 4])
    def test_pergunta_fora_do_intervalo(self, quiz_ctrl, numero):
        with pytest.raises(NumeroInvalido):
            quiz_ctrl.pergunta(quiz_ctrl.iniciar("q1"), numero)

    def test_responder_sem_selecionar_orienta_a_pessoa(self, servico, quiz_ctrl):
        sessao = quiz_ctrl.iniciar("q1")
        with pytest.raises(SemAlternativaSelecionada):
            quiz_ctrl.responder(sessao, 1, None)
        servico.responder_quiz.assert_not_called()

    def test_responder_correta_registra_e_retorna_feedback(self, servico, quiz_ctrl):
        servico.responder_quiz.return_value = _resposta(True)
        sessao = quiz_ctrl.iniciar("q1")
        r = quiz_ctrl.responder(sessao, 1, "a")
        assert r.correta is True
        assert sessao.respostas == {"p1": "a"}
        servico.responder_quiz.assert_called_once_with("q1", "p1", "a")

    def test_responder_incorreta_tambem_registra(self, servico, quiz_ctrl):
        servico.responder_quiz.return_value = _resposta(False)
        sessao = quiz_ctrl.iniciar("q1")
        assert quiz_ctrl.responder(sessao, 1, "b").pode_tentar_novamente is True
        assert sessao.respostas == {"p1": "b"}

    def test_alternativa_invalida_nao_registra(self, servico, quiz_ctrl):
        servico.responder_quiz.side_effect = AlternativaInvalida("z")
        sessao = quiz_ctrl.iniciar("q1")
        with pytest.raises(AlternativaInvalida):
            quiz_ctrl.responder(sessao, 1, "z")
        assert sessao.respostas == {}

    def test_nova_tentativa_substitui_a_resposta_anterior(self, servico, quiz_ctrl):
        servico.responder_quiz.side_effect = [_resposta(False), _resposta(True)]
        sessao = quiz_ctrl.iniciar("q1")
        quiz_ctrl.responder(sessao, 1, "b")
        quiz_ctrl.responder(sessao, 1, "a")
        assert sessao.respostas == {"p1": "a"}

    def test_proxima_pendente_avanca_e_termina(self, servico, quiz_ctrl):
        servico.responder_quiz.return_value = _resposta(True)
        sessao = quiz_ctrl.iniciar("q1")
        assert quiz_ctrl.proxima_pendente(sessao) == 1
        quiz_ctrl.responder(sessao, 1, "a")
        assert quiz_ctrl.proxima_pendente(sessao) == 2
        quiz_ctrl.responder(sessao, 2, "b")
        quiz_ctrl.responder(sessao, 3, "a")
        assert quiz_ctrl.proxima_pendente(sessao) is None

    def test_resultado_incompleto_lanca_erro(self, quiz_ctrl):
        with pytest.raises(QuizIncompleto):
            quiz_ctrl.resultado(quiz_ctrl.iniciar("q1"))

    def test_resultado_completo_usa_o_servico(self, servico, quiz_ctrl):
        servico.responder_quiz.return_value = _resposta(True)
        servico.calcular_resultado.return_value = ResultadoQuiz(2, 3, "2 de 3")
        sessao = quiz_ctrl.iniciar("q1")
        for n, alt in [(1, "a"), (2, "a"), (3, "a")]:
            quiz_ctrl.responder(sessao, n, alt)
        r = quiz_ctrl.resultado(sessao)
        assert (r.acertos, r.total) == (2, 3)
        servico.calcular_resultado.assert_called_once_with(
            "q1", {"p1": "a", "p2": "a", "p3": "a"}
        )


# ------------------------------------------------------------------ US09 / US06
from nheengatupi.controllers.dicionario_controller import DicionarioController
from nheengatupi.controllers.progresso_sessao import ProgressoSessao
from nheengatupi.controllers.revisao_controller import RevisaoController
from nheengatupi.domain.models import ConteudoRevisao, ResultadoBusca
from nheengatupi.services.conteudo_service import ConteudoLinguisticoService
from nheengatupi.services.progresso_revisao_service import ProgressoRevisaoService


class TestDicionarioController:
    def test_pesquisar_delega_ao_servico(self):
        servico = create_autospec(ConteudoLinguisticoService, instance=True)
        servico.pesquisar.return_value = ResultadoBusca("x", ())
        r = DicionarioController(servico).pesquisar("x")
        assert r.termo == "x"
        servico.pesquisar.assert_called_once_with("x")


class TestProgressoSessao:
    def test_comeca_vazio(self):
        assert ProgressoSessao().ids() == []

    def test_registra_conclusao_sem_duplicar_e_mantem_ordem(self):
        p = ProgressoSessao()
        for lid in ("l2", "l1", "l2"):
            p.registrar_conclusao(lid)
        assert p.ids() == ["l2", "l1"]

    def test_ids_retorna_copia(self):
        p = ProgressoSessao()
        p.registrar_conclusao("l1")
        p.ids().append("intruso")
        assert p.ids() == ["l1"]


class TestConclusaoDeLicao:
    def test_so_conclui_ao_chegar_na_ultima_etapa(self, servico, licao_publicada):
        ctrl, progresso = LicaoController(servico), ProgressoSessao()
        assert ctrl.concluir_se_ultima(licao_publicada, 1, progresso) is False
        assert progresso.ids() == []
        assert ctrl.concluir_se_ultima(licao_publicada, 2, progresso) is True
        assert progresso.ids() == ["l1"]

    def test_repetir_a_ultima_etapa_nao_duplica(self, servico, licao_publicada):
        ctrl, progresso = LicaoController(servico), ProgressoSessao()
        ctrl.concluir_se_ultima(licao_publicada, 2, progresso)
        ctrl.concluir_se_ultima(licao_publicada, 2, progresso)
        assert progresso.ids() == ["l1"]


class TestRevisaoController:
    def test_monta_revisao_com_as_licoes_concluidas_da_sessao(self):
        servico = create_autospec(ProgressoRevisaoService, instance=True)
        servico.montar_revisao.return_value = ConteudoRevisao((), (), "vazio")
        progresso = ProgressoSessao()
        progresso.registrar_conclusao("l1")
        r = RevisaoController(servico).montar(progresso)
        assert r.vazio is True
        servico.montar_revisao.assert_called_once_with(["l1"])
