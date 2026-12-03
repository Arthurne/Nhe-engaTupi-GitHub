"""Testes da interface (Streamlit AppTest) com o conteúdo real de demonstração.

Cobrem os cenários de aceitação das telas 1 (lições) e 2 (quiz).
"""
import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")
TIPOS_DE_TEXTO = ("title", "header", "subheader", "markdown", "caption", "success", "info", "warning", "error")


def iniciar():
    return AppTest.from_file(APP, default_timeout=15).run()


def textos(at):
    partes = []
    for tipo in TIPOS_DE_TEXTO:
        partes += [str(el.value) for el in getattr(at, tipo)]
    return "\n".join(partes)


def botao(at, rotulo):
    return next(b for b in at.button if b.label == rotulo)


def tem_botao(at, rotulo):
    return any(b.label == rotulo for b in at.button)


def abrir_primeira_licao(at):
    return botao(at, "Abrir lição").click().run()


def ir_ate_o_quiz(at):
    at = abrir_primeira_licao(at)
    while tem_botao(at, "Próxima →"):
        at = botao(at, "Próxima →").click().run()
    return botao(at, "Fazer o quiz").click().run()


def responder(at, alternativa_id):
    at.radio[0].set_value(alternativa_id)
    return botao(at, "Confirmar resposta").click().run()


# ------------------------------------------------------------------ US01
def test_us01_tela_inicial_lista_licoes():
    at = iniciar()
    assert not at.exception
    t = textos(at)
    assert "Lugares e natureza" in t and "Pessoas" in t
    assert "Animais" in t
    assert len([b for b in at.button if b.label == "Abrir lição"]) == 3


def test_us01_sem_licoes_exibe_mensagem_amigavel(tmp_path, monkeypatch):
    vazio = tmp_path / "vazio.json"
    vazio.write_text(json.dumps({"licoes": [], "quizzes": []}), encoding="utf-8")
    monkeypatch.setenv("NHEENGATUPI_CONTEUDO", str(vazio))
    at = iniciar()
    assert not at.exception
    assert "Não há lições disponíveis" in textos(at)


def test_us01_conteudo_ilegivel_mostra_erro_amigavel(tmp_path, monkeypatch):
    quebrado = tmp_path / "quebrado.json"
    quebrado.write_text("{ nao e json", encoding="utf-8")
    monkeypatch.setenv("NHEENGATUPI_CONTEUDO", str(quebrado))
    at = iniciar()
    assert not at.exception  # sem traceback para a pessoa usuária
    assert "Não foi possível carregar o conteúdo" in textos(at)


def test_us01_abrir_licao_mostra_etapa_e_permite_avancar():
    at = abrir_primeira_licao(iniciar())
    assert "Etapa 1 de 4" in textos(at)
    assert not tem_botao(at, "← Anterior")
    at = botao(at, "Próxima →").click().run()
    assert "Etapa 2 de 4" in textos(at)
    assert tem_botao(at, "← Anterior")


def test_us01_ultima_etapa_oferece_quiz():
    at = abrir_primeira_licao(iniciar())
    for _ in range(3):
        at = botao(at, "Próxima →").click().run()
    assert "Etapa 4 de 4" in textos(at)
    assert tem_botao(at, "Fazer o quiz") and not tem_botao(at, "Próxima →")


def test_us01_exibe_aviso_de_conteudo_em_validacao():
    at = abrir_primeira_licao(iniciar())
    assert "Conteúdo em validação linguística" in textos(at)  # UE06/UE21/UE25


def test_us01_voltar_retorna_a_lista_de_licoes():
    at = abrir_primeira_licao(iniciar())
    at = botao(at, "← Voltar às lições").click().run()
    assert "Lições básicas de Tupi" in textos(at)


def test_us01_nao_pede_dados_pessoais():
    # UE15: nenhuma tela exige cadastro, e-mail ou senha.
    at = abrir_primeira_licao(iniciar())
    assert len(at.text_input) == 0


# ------------------------------------------------------------------ US02
def test_us02_exibe_pergunta_com_alternativas():
    at = ir_ate_o_quiz(iniciar())
    assert "Pergunta 1 de 3" in textos(at)
    assert len(at.radio) == 1
    assert at.radio[0].value is None  # nada pré-selecionado
    assert "Casa" in at.radio[0].options and "Aldeia" in at.radio[0].options


def test_us02_resposta_correta_mostra_feedback():
    at = responder(ir_ate_o_quiz(iniciar()), "a")
    t = textos(at)
    assert "Resposta correta" in t
    assert "significa casa" in t
    assert not tem_botao(at, "Tentar novamente")


def test_us02_resposta_incorreta_mostra_explicacao_e_tentar_novamente():
    at = responder(ir_ate_o_quiz(iniciar()), "b")
    t = textos(at)
    assert "errar faz parte de aprender" in t
    assert "significa casa" in t  # explicação
    assert tem_botao(at, "Tentar novamente")


def test_us02_confirmar_sem_selecionar_orienta_a_pessoa():
    at = ir_ate_o_quiz(iniciar())
    at = botao(at, "Confirmar resposta").click().run()
    assert "Selecione uma alternativa" in textos(at)


def test_us02_tentar_novamente_permite_corrigir_a_resposta():
    at = responder(ir_ate_o_quiz(iniciar()), "b")
    at = botao(at, "Tentar novamente").click().run()
    assert at.radio[0].value is None
    at = responder(at, "a")
    assert "Resposta correta" in textos(at)


def test_us02_resultado_final_com_tres_acertos():
    at = ir_ate_o_quiz(iniciar())
    for alternativa in ("a", "b", "c"):
        at = responder(at, alternativa)
        rotulo = "Ver resultado" if tem_botao(at, "Ver resultado") else "Próxima pergunta"
        at = botao(at, rotulo).click().run()
    t = textos(at)
    assert "3 de 3" in t
    assert tem_botao(at, "Refazer o quiz")


def test_us02_resultado_com_erro_nao_e_punitivo():
    at = ir_ate_o_quiz(iniciar())
    for alternativa in ("b", "a", "a"):  # 0 acertos
        at = responder(at, alternativa)
        rotulo = "Ver resultado" if tem_botao(at, "Ver resultado") else "Próxima pergunta"
        at = botao(at, rotulo).click().run()
    t = textos(at)
    assert "0 de 3" in t and "refazer o quiz" in t


def test_us02_refazer_quiz_reinicia_sem_respostas_anteriores():
    at = ir_ate_o_quiz(iniciar())
    for alternativa in ("a", "b", "c"):
        at = responder(at, alternativa)
        rotulo = "Ver resultado" if tem_botao(at, "Ver resultado") else "Próxima pergunta"
        at = botao(at, rotulo).click().run()
    at = botao(at, "Refazer o quiz").click().run()
    assert "Pergunta 1 de 3" in textos(at)
    assert at.radio[0].value is None


# ------------------------------------------------------------------ navegação
def test_navegacao_principal_tem_licoes_dicionario_e_revisao():
    at = iniciar()
    for rotulo in ("Lições", "Dicionário", "Revisão"):
        assert tem_botao(at, rotulo)


# ------------------------------------------------------------------ US09
def abrir_dicionario():
    return botao(iniciar(), "Dicionário").click().run()


def pesquisar(at, termo):
    at.text_input[0].set_value(termo)
    return botao(at, "Pesquisar").click().run()


def test_us09_tela_do_dicionario_tem_campo_de_busca():
    at = abrir_dicionario()
    assert not at.exception
    assert "Dicionário Tupi-Português" in textos(at)
    assert len(at.text_input) == 1 and tem_botao(at, "Pesquisar")


def test_us09_busca_existente_exibe_significado_contexto_e_fonte():
    at = pesquisar(abrir_dicionario(), "oca")
    t = textos(at)
    assert "Significado:" in t and "casa" in t
    assert "Contexto:" in t
    assert "Fonte:" in t and "NAVARRO" in t


def test_us09_busca_sem_acento_encontra_a_palavra():
    assert "árvore, madeira" in textos(pesquisar(abrir_dicionario(), "ybyra"))


def test_us09_busca_exibe_variante_quando_disponivel():
    t = textos(pesquisar(abrir_dicionario(), "cunha"))
    assert "kunhã" in t and "grafia usada no português" in t


def test_us09_sem_resultado_informa_e_mantem_o_campo_para_nova_consulta():
    at = pesquisar(abrir_dicionario(), "xyz")
    assert "Não encontramos resultados" in textos(at)
    assert len(at.text_input) == 1  # permite nova consulta
    at = pesquisar(at, "pirá")
    assert "peixe" in textos(at)


def test_us09_busca_em_branco_pede_que_digite():
    assert "Digite" in textos(pesquisar(abrir_dicionario(), ""))


def test_us09_sinaliza_conteudo_em_validacao():
    t = textos(pesquisar(abrir_dicionario(), "oca"))
    assert "Conteúdo em validação linguística" in t  # UE09/UE21


# ------------------------------------------------------------------ US06
def abrir_revisao(at=None):
    return botao(at or iniciar(), "Revisão").click().run()


def concluir_primeira_licao(at):
    at = abrir_primeira_licao(at)
    while tem_botao(at, "Próxima →"):
        at = botao(at, "Próxima →").click().run()
    return at


def test_us06_historico_vazio_informa_que_nao_ha_conteudos():
    at = abrir_revisao()
    assert not at.exception
    assert "não há conteúdos para revisar" in textos(at).lower()
    assert tem_botao(at, "Ir para as lições")


def test_us06_licao_concluida_aparece_na_revisao_com_palavras():
    at = abrir_revisao(concluir_primeira_licao(iniciar()))
    t = textos(at)
    assert "Lugares e natureza" in t
    assert "oca" in t and "casa" in t  # palavras da lição
    assert "Pessoas" not in t  # lição não concluída fica de fora
    assert tem_botao(at, "Reabrir lição")


def test_us06_ler_so_o_inicio_da_licao_nao_conta_como_concluida():
    at = abrir_primeira_licao(iniciar())  # etapa 1 de 4
    assert "não há conteúdos para revisar" in textos(abrir_revisao(at)).lower()


def test_us06_reabrir_licao_volta_para_a_primeira_etapa():
    at = abrir_revisao(concluir_primeira_licao(iniciar()))
    at = botao(at, "Reabrir lição").click().run()
    assert "Etapa 1 de 4" in textos(at)


def test_us06_revisao_e_privada_e_nao_expoe_erros_de_quiz():
    at = ir_ate_o_quiz(iniciar())
    at = responder(at, "b")  # erra de propósito
    at = abrir_revisao(at)
    t = textos(at).lower()
    assert "privada" in t
    assert "errou" not in t and "incorret" not in t
    assert len(at.text_input) == 0  # sem dados pessoais (UE15)


# ------------------------------------------------------------------ vocabulário de animais (lista da equipe)
def test_us09_busca_de_palavra_com_apostrofo_sem_digitar_o_apostrofo():
    assert "macaco" in textos(pesquisar(abrir_dicionario(), "kai"))


def test_us09_busca_por_prefixo_mostra_mais_de_uma_entrada():
    t = textos(pesquisar(abrir_dicionario(), "guyra"))
    assert "pássaro" in t and "galinha" in t


def test_us09_busca_de_animal_do_vocabulario_da_equipe():
    t = textos(pesquisar(abrir_dicionario(), "iaguarete"))
    assert "onça" in t and "Fonte:" in t


def test_us01_licao_animais_aparece_como_terceira_licao_com_cinco_etapas():
    at = iniciar()
    abrir = [b for b in at.button if b.label == "Abrir lição"]
    at = abrir[2].click().run()
    t = textos(at)
    assert "Animais" in t and "Etapa 1 de 5" in t
    assert "Conteúdo em validação linguística" in t
