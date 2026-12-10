"""Testes de integridade, rotas e verificação das 10 Lições e 20 Quizzes de Tupi Antigo."""

import re

from fastapi.testclient import TestClient

from nheengatupi.modules.tupi_dictionary.data import VOCAB_ENTRIES
from nheengatupi.modules.tupi_pedagogy.data import TUPI_LESSONS, TUPI_QUIZZES


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def test_10_lessons_cover_all_79_vocab_items_and_separate_lesson_10_places() -> None:
    """Confirma 10 lições completas, grafia fiel e topônimos separados na Lição 10."""
    assert len(TUPI_LESSONS) == 10
    assert [lesson.number for lesson in TUPI_LESSONS] == list(range(1, 11))
    assert len(TUPI_LESSONS[0].notes) == 3

    lesson_pairs = [
        (pair.term_tupi, pair.meaning_pt, pair.category)
        for lesson in TUPI_LESSONS
        if not lesson.is_place_names_lesson
        for pair in lesson.pairs
    ]
    dict_pairs = [(e.term_tupi, e.meaning_pt, e.category) for e in VOCAB_ENTRIES]

    assert len(lesson_pairs) == 79
    assert set(lesson_pairs) == set(dict_pairs)

    # Confere lição 10 como topônimos separados
    lesson10 = TUPI_LESSONS[9]
    assert lesson10.is_place_names_lesson is True
    assert len(lesson10.pairs) == 0
    assert len(lesson10.places) == 30
    assert "Rio Tinto, Baía da Traição e Marcação" in (lesson10.intro_text or "")


def test_20_quizzes_structure_and_exact_orthography() -> None:
    """Confirma 20 quizzes com 4 alternativas e grafia exata da fonte."""
    assert len(TUPI_QUIZZES) == 20
    assert [q.number for q in TUPI_QUIZZES] == list(range(1, 21))

    for quiz in TUPI_QUIZZES:
        keys = [opt.key for opt in quiz.options]
        assert keys == ["a", "b", "c", "d"]
        assert quiz.correct_key in keys
        assert quiz.explanation.strip()

    assert TUPI_QUIZZES[1].correct_key == "b"  # Quiz 2: îagûara -> onça
    assert TUPI_QUIZZES[7].correct_key == "b"  # Quiz 8: mokõî -> dois
    assert TUPI_QUIZZES[16].options[0].text == "ypy"  # Quiz 17: grafia latina ypy


def test_tupi_lessons_and_quizzes_routes_and_answer_verification(client: TestClient) -> None:
    """Testa /licoes, /licoes/{n}, /quizzes-tupi e verificação HTMX/SSR com explicação."""
    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/licoes"' in home.text
    assert 'href="/quizzes-tupi"' in home.text

    lessons_page = client.get("/licoes")
    assert lessons_page.status_code == 200
    assert "10 Lições de Tupi Antigo" in lessons_page.text
    assert "Lição 1 — O que é este material e como ler o tupi antigo" in lessons_page.text
    assert "Lição 10 — Nomes de lugares da Paraíba de origem tupi (Parte 2)" in lessons_page.text
    assert "kunumĩgûasu" in lessons_page.text
    assert "(oîo)irundyk" in lessons_page.text
    assert "Rio Tinto, Baía da Traição e Marcação" in lessons_page.text

    # Detalhe de lição isolada e 404 para inexistente
    assert client.get("/licoes/7").status_code == 200
    assert "potigûara" in client.get("/licoes/7").text
    assert client.get("/licoes/11").status_code == 404

    # Página de quizzes lista os 20 quizzes sem expor explicações antes da resposta
    quizzes_page = client.get("/quizzes-tupi")
    assert quizzes_page.status_code == 200
    assert "Quiz 1 — Qual é o significado de" in quizzes_page.text
    assert "Quiz 20 — Quais três nomes de municípios" in quizzes_page.text
    assert "Explicação: Na categoria Natureza" not in quizzes_page.text
    csrf = _extract_csrf(quizzes_page.text)

    # Verificação via HTMX: resposta errada e resposta correta
    wrong_resp = client.post(
        "/quizzes-tupi/2/check",
        data={"selected_option": "a", "csrf_token": csrf},
        headers={"HX-Request": "true"},
    )
    assert wrong_resp.status_code == 200
    assert "Vale revisar com calma" in wrong_resp.text
    assert "îagûara corresponde a “onça”" in wrong_resp.text

    right_resp = client.post(
        "/quizzes-tupi/2/check",
        data={"selected_option": "b", "csrf_token": csrf},
        headers={"HX-Request": "true"},
    )
    assert right_resp.status_code == 200
    assert "Resposta correta!" in right_resp.text
    assert "îagûara corresponde a “onça”" in right_resp.text

    # Verificação sem HTMX (fallback formulário HTML completo) e opção inválida (422)
    ssr_resp = client.post(
        "/quizzes-tupi/17/check",
        data={"selected_option": "a", "csrf_token": csrf},
    )
    assert ssr_resp.status_code == 200
    assert "Resposta correta!" in ssr_resp.text
    assert "ypy é “primeiro (ordinal)”" in ssr_resp.text

    invalid_resp = client.post(
        "/quizzes-tupi/1/check",
        data={"selected_option": "", "csrf_token": csrf},
        headers={"HX-Request": "true"},
    )
    assert invalid_resp.status_code == 422
    assert "Selecione uma alternativa válida" in invalid_resp.text
