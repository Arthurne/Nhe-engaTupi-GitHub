"""Testes unitários de normalização tolerante a acentos sem alterar grafia original."""

from nheengatupi.modules.dictionary.normalization import normalize_search_text


def test_normalize_search_text_removes_accents_and_preserves_original() -> None:
    """Normaliza acentos e caixa apenas para busca sem modificar a string original."""
    original = "Áçêntuãção   Éxempló"
    normalized = normalize_search_text(original)

    assert normalized == "acentuacao exemplo"
    assert original == "Áçêntuãção   Éxempló"
