"""Telas do Nhe’engaTupi em Streamlit (View) — US01 (lições) e US02 (quizzes)."""
from __future__ import annotations

import streamlit as st

from nheengatupi.controllers.licao_controller import MENSAGEM_SEM_LICOES
from nheengatupi.controllers.progresso_sessao import ProgressoSessao
from nheengatupi.domain.erros import (
    AlternativaInvalida,
    ConteudoInvalido,
    LicaoNaoEncontrada,
    NumeroInvalido,
    PerguntaNaoEncontrada,
    QuizIncompleto,
    QuizNaoEncontrado,
    SemAlternativaSelecionada,
)
from nheengatupi.ui.fabrica import criar_controllers

MSG_SEM_SELECAO = "Selecione uma alternativa para confirmar."
MSG_ALTERNATIVA_INVALIDA = "Alternativa inválida. Escolha uma das opções exibidas."
MSG_CONTEUDO_INDISPONIVEL = "Não foi possível carregar o conteúdo agora. Tente novamente mais tarde."
MSG_NAO_ENCONTRADO = "Não encontramos esse conteúdo. Volte às lições para escolher outro."
AVISO_VALIDACAO = (
    "**Conteúdo em validação linguística.** Estas informações ainda não foram validadas "
    "por especialistas; podem existir variantes de grafia e de significado."
)


# ----------------------------------------------------------------- estado e navegação
def _controllers():
    if "_ctrl" not in st.session_state:
        st.session_state["_ctrl"] = criar_controllers()
    return st.session_state["_ctrl"]


def _progresso() -> ProgressoSessao:
    if "progresso" not in st.session_state:
        st.session_state["progresso"] = ProgressoSessao()
    return st.session_state["progresso"]


def _ir(tela: str) -> None:
    st.session_state["tela"] = tela


def _abrir_licao(licao_id: str) -> None:
    st.session_state.update(tela="licao", licao_id=licao_id, etapa=1)


def _mudar_etapa(delta: int) -> None:
    st.session_state["etapa"] += delta


def _iniciar_quiz(quiz_id: str) -> None:
    quiz_ctrl = _controllers().quiz
    st.session_state.update(
        tela="quiz",
        sessao=quiz_ctrl.iniciar(quiz_id),
        pergunta=1,
        feedback=None,
        tentativa=0,
        rodada=st.session_state.get("rodada", 0) + 1,
    )


def _tentar_novamente() -> None:
    st.session_state.update(feedback=None, tentativa=st.session_state["tentativa"] + 1)


def _proxima_pergunta() -> None:
    st.session_state.update(pergunta=st.session_state["pergunta"] + 1, feedback=None, tentativa=0)


# ----------------------------------------------------------------- telas
def _tela_inicio() -> None:
    licoes = _controllers().licao.listar()
    st.title("Lições básicas de Tupi")
    if not licoes:
        st.info(MENSAGEM_SEM_LICOES)
        return
    st.write("Escolha uma lição para começar. Você não precisa criar conta.")
    for licao in licoes:
        with st.container(border=True):
            st.subheader(licao.titulo)
            st.write(licao.descricao)
            st.caption(f"{len(licao.etapas)} etapas")
            st.button("Abrir lição", key=f"abrir_{licao.id}", on_click=_abrir_licao, args=(licao.id,))


def _tela_licao() -> None:
    licao_ctrl = _controllers().licao
    licao = licao_ctrl.abrir(st.session_state["licao_id"])
    numero = st.session_state["etapa"]
    etapa = licao_ctrl.obter_etapa(licao, numero)
    total = len(licao.etapas)
    licao_ctrl.concluir_se_ultima(licao, numero, _progresso())

    st.button("← Voltar às lições", key="voltar", on_click=_ir, args=("inicio",))
    st.title(licao.titulo)
    st.caption(f"Etapa {numero} de {total}")
    st.progress(numero / total)
    st.subheader(etapa.titulo)
    st.markdown("\n\n".join(etapa.conteudo.split("\n")))

    if licao.validacao != "validada":
        st.warning(AVISO_VALIDACAO)
        if licao.fonte:
            st.caption(licao.fonte)

    anterior, proximo = st.columns(2)
    with anterior:
        if numero > 1:
            st.button("← Anterior", key="anterior", on_click=_mudar_etapa, args=(-1,))
    with proximo:
        quiz = licao_ctrl.quiz_ao_final(licao, numero)
        if numero < total:
            st.button("Próxima →", key="proxima", on_click=_mudar_etapa, args=(1,))
        elif quiz:
            st.button("Fazer o quiz", key="fazer_quiz", on_click=_iniciar_quiz, args=(quiz.id,))
        else:
            st.button("Concluir", key="concluir", on_click=_ir, args=("inicio",))


def _tela_quiz() -> None:
    quiz_ctrl = _controllers().quiz
    sessao = st.session_state["sessao"]
    numero = st.session_state["pergunta"]
    pergunta = quiz_ctrl.pergunta(sessao, numero)
    total = len(sessao.quiz.perguntas)
    feedback = st.session_state.get("feedback")

    st.title(sessao.quiz.titulo)
    st.caption(f"Pergunta {numero} de {total}")
    st.progress(numero / total)

    textos = {a.id: a.texto for a in pergunta.alternativas}
    escolha = st.radio(
        pergunta.enunciado,
        options=list(textos),
        format_func=textos.get,
        index=None,
        key=f"alt_{st.session_state['rodada']}_{numero}_{st.session_state['tentativa']}",
        disabled=feedback is not None,
    )

    if feedback is None:
        if st.button("Confirmar resposta", key="confirmar"):
            try:
                st.session_state["feedback"] = quiz_ctrl.responder(sessao, numero, escolha)
                st.rerun()
            except SemAlternativaSelecionada:
                st.warning(MSG_SEM_SELECAO)
            except AlternativaInvalida:
                st.error(MSG_ALTERNATIVA_INVALIDA)
        return

    _exibir_feedback(feedback)
    _botoes_apos_resposta(feedback, ultima=numero == total)


def _exibir_feedback(feedback) -> None:
    """Feedback sempre com texto (não só cor) e com explicação (UE02, UE04, UE20)."""
    if feedback.correta:
        st.success(f"✔ {feedback.mensagem}")
    else:
        st.info(f"ℹ {feedback.mensagem}")
    st.markdown(f"**Explicação:** {feedback.explicacao}")


def _botoes_apos_resposta(feedback, ultima: bool) -> None:
    if feedback.pode_tentar_novamente:
        st.button("Tentar novamente", key="tentar", on_click=_tentar_novamente)
    if ultima:
        st.button("Ver resultado", key="ver_resultado", on_click=_ir, args=("resultado",))
    else:
        st.button("Próxima pergunta", key="proxima_pergunta", on_click=_proxima_pergunta)


def _exibir_entrada(entrada) -> None:
    with st.container(border=True):
        st.subheader(entrada.termo)
        st.markdown(f"**Significado:** {entrada.significado}")
        if entrada.contexto:
            st.markdown(f"**Contexto:** {entrada.contexto}")
        if entrada.variantes:
            linhas = [f"{v.forma} — {v.nota}" if v.nota else v.forma for v in entrada.variantes]
            st.markdown("**Variantes:** " + "; ".join(linhas))
        if entrada.fonte:
            st.markdown(f"**Fonte:** {entrada.fonte}")


def _tela_dicionario() -> None:
    dicionario = _controllers().dicionario
    st.title("Dicionário Tupi-Português")
    st.write("Pesquise uma palavra em Tupi para ver o significado, o contexto e a fonte.")
    with st.form("form_busca"):
        termo = st.text_input("Palavra em Tupi", key="busca_texto")
        enviado = st.form_submit_button("Pesquisar")
    if enviado:
        st.session_state["busca_termo"] = termo
    consultado = st.session_state.get("busca_termo")
    if consultado is None:
        return
    resultado = dicionario.pesquisar(consultado)
    if not resultado.entradas:
        st.info(resultado.mensagem)
        return
    if any(e.validacao != "validada" for e in resultado.entradas):
        st.warning(AVISO_VALIDACAO)
    for entrada in resultado.entradas:
        _exibir_entrada(entrada)


def _tela_revisao() -> None:
    revisao = _controllers().revisao.montar(_progresso())
    st.title("Revisão")
    st.caption("Sua revisão é privada e fica apenas nesta sessão; nada é compartilhado.")
    if revisao.vazio:
        st.info(revisao.mensagem)
        st.button("Ir para as lições", key="ir_licoes", on_click=_ir, args=("inicio",))
        return
    st.subheader("Lições concluídas")
    for licao in revisao.licoes:
        with st.container(border=True):
            st.write(licao.titulo)
            st.button("Reabrir lição", key=f"reabrir_{licao.id}", on_click=_abrir_licao, args=(licao.id,))
    if revisao.palavras:
        st.subheader("Palavras que você já estudou")
        st.markdown("\n\n".join(f"**{p.termo}** — {p.significado}" for p in revisao.palavras))


def _tela_resultado() -> None:
    quiz_ctrl = _controllers().quiz
    sessao = st.session_state["sessao"]
    try:
        resultado = quiz_ctrl.resultado(sessao)
    except QuizIncompleto:
        st.session_state.update(tela="quiz", pergunta=quiz_ctrl.proxima_pendente(sessao), feedback=None)
        st.rerun()
        return
    st.title(f"Resultado — {sessao.quiz.titulo}")
    st.success(f"**{resultado.acertos} de {resultado.total}**\n\n{resultado.mensagem}")
    st.button("Refazer o quiz", key="refazer", on_click=_iniciar_quiz, args=(sessao.quiz.id,))
    st.button("Voltar às lições", key="voltar_resultado", on_click=_ir, args=("inicio",))


TELAS = {
    "inicio": _tela_inicio,
    "licao": _tela_licao,
    "quiz": _tela_quiz,
    "resultado": _tela_resultado,
    "dicionario": _tela_dicionario,
    "revisao": _tela_revisao,
}

# Seções da navegação principal: (chave, rótulo, tela de destino)
SECOES = (("licoes", "Lições", "inicio"), ("dicionario", "Dicionário", "dicionario"), ("revisao", "Revisão", "revisao"))


def _secao_atual(tela: str) -> str:
    return tela if tela in ("dicionario", "revisao") else "licoes"


def _barra_navegacao() -> None:
    atual = _secao_atual(st.session_state["tela"])
    for coluna, (chave, rotulo, destino) in zip(st.columns(len(SECOES)), SECOES):
        coluna.button(
            rotulo,
            key=f"nav_{chave}",
            type="primary" if chave == atual else "secondary",
            on_click=_ir,
            args=(destino,),
        )


def main() -> None:
    st.set_page_config(page_title="Nhe’engaTupi", page_icon="📖", layout="centered")
    st.session_state.setdefault("tela", "inicio")
    _barra_navegacao()
    try:
        TELAS[st.session_state["tela"]]()
    except ConteudoInvalido:
        st.error(MSG_CONTEUDO_INDISPONIVEL)
    except (LicaoNaoEncontrada, QuizNaoEncontrado, PerguntaNaoEncontrada, NumeroInvalido):
        st.error(MSG_NAO_ENCONTRADO)
        st.button("← Voltar às lições", key="voltar_erro", on_click=_ir, args=("inicio",))
    st.divider()
    st.caption("Projeto acadêmico — UFPB. Conteúdo de demonstração, em validação linguística.")
