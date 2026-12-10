"""Testes de integridade, busca e interface para o Dicionário Tupi — Potiguara da Paraíba."""

from fastapi.testclient import TestClient

from nheengatupi.modules.tupi_dictionary.data import (
    PLACE_NAME_ENTRIES,
    VOCAB_CATEGORIES,
    VOCAB_ENTRIES,
)
from nheengatupi.modules.tupi_dictionary.service import search_tupi_dictionary


def test_part1_has_exact_79_unique_entries_and_preserves_orthography() -> None:
    """Confirma 79 verbetes da Parte 1 sem duplicações/omissões e com grafia preservada."""
    assert len(VOCAB_ENTRIES) == 79
    terms = [entry.term_tupi for entry in VOCAB_ENTRIES]
    assert len(set(terms)) == 79

    # Amostra representativa de caracteres especiais, apóstrofos, parênteses e formas alternativas
    by_term = {entry.term_tupi: entry for entry in VOCAB_ENTRIES}
    assert by_term["abá"].meaning_pt == "homem, índio, ser humano"
    assert by_term["abá"].category == "Pessoas e parentesco"
    assert by_term["apŷaba"].category == "Pessoas e parentesco"
    assert by_term["gûara"].category == "O nome do povo"
    assert by_term["kunhãtã'ĩ"].meaning_pt == "menina"
    assert by_term["mirĩ, 'í"].meaning_pt == "pequeno"
    assert by_term["peẽ"].category == "Pronomes"
    assert by_term["potigûara"].meaning_pt == "comedor de camarão; o povo Potiguara"
    assert by_term["pûera, ûera"].meaning_pt == "ruim, velho, morto (conforme a fonte)"
    assert by_term["(t)atá"].meaning_pt == "fogo"
    assert by_term["tapy'yîa"].meaning_pt == "escravo"
    assert by_term["ûasu, usu"].meaning_pt == "grande"
    assert by_term["'y"].meaning_pt == "água, rio"
    assert by_term["ypy"].category == "Números"

    # Todas as categorias pertencem exatamente às 9 categorias da fonte
    assert {entry.category for entry in VOCAB_ENTRIES} == set(VOCAB_CATEGORIES)
    assert len(VOCAB_CATEGORIES) == 9


def test_part2_places_are_separate_and_faithful_to_pdf() -> None:
    """Confirma 30 municípios da Parte 2 separados do vocabulário comum."""
    assert len(PLACE_NAME_ENTRIES) == 30
    municipalities = [place.municipality for place in PLACE_NAME_ENTRIES]
    assert len(set(municipalities)) == 30
    assert municipalities[0] == "Paraíba"
    assert "Mamanguape" in municipalities
    assert "Umbuzeiro" in municipalities

    by_name = {place.municipality: place for place in PLACE_NAME_ENTRIES}
    assert by_name["Paraíba"].observation == "Navarro (2013)"
    assert "Zomé, Tomé, Zuma" in by_name["Sumé"].observation
    assert "Potimbura" in by_name["Pitimbu"].observation

    # Municípios ausentes na obra de referência não devem constar como registros
    for absent in ("Rio Tinto", "Baía da Traição", "Marcação"):
        assert absent not in by_name


def test_tupi_dictionary_search_accents_apostrophes_and_categories() -> None:
    """Testa pesquisa em Tupi, português, sinais especiais e filtro por categoria."""
    # Busca sem acento encontra forma acentuada preservando grafia original
    potiguara = search_tupi_dictionary(query="potiguara")
    assert [e.term_tupi for e in potiguara.vocab_items] == ["potigûara"]

    # Busca sem apóstrofo e com apóstrofo encontram ka'a, ka'api, ka'apiûara
    kaa_no_apos = search_tupi_dictionary(query="kaa")
    kaa_with_apos = search_tupi_dictionary(query="ka'a")
    assert [e.term_tupi for e in kaa_no_apos.vocab_items] == ["ka'a", "ka'api", "ka'apiûara"]
    assert [e.term_tupi for e in kaa_with_apos.vocab_items] == ["ka'a", "ka'api", "ka'apiûara"]

    # Busca sem parênteses encontra (t)atá
    tata = search_tupi_dictionary(query="tata")
    assert any(e.term_tupi == "(t)atá" for e in tata.vocab_items)

    # Busca por significado em português sem acento encontra 'y
    agua = search_tupi_dictionary(query="agua")
    assert any(e.term_tupi == "'y" for e in agua.vocab_items)

    # Filtro por categoria isola exatamente os itens da categoria
    cores = search_tupi_dictionary(category="Cores")
    assert len(cores.vocab_items) == 5
    assert all(e.category == "Cores" for e in cores.vocab_items)

    # Pesquisa de municípios é independente e não mistura com vocabulário comum
    places = search_tupi_dictionary(place_query="jacare")
    assert [p.municipality for p in places.place_items] == ["Jacaraú"]
    assert places.total_vocab == 79


def test_tupi_dictionary_http_routes_htmx_and_empty_states(client: TestClient) -> None:
    """Testa rota HTTP /dicionario, HTMX, mensagens vazias, fontes e ressalvas."""
    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/dicionario"' in home.text

    page = client.get("/dicionario")
    assert page.status_code == 200
    assert "Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba" in page.text
    assert "tupi antigo" in page.text
    assert "Exibindo 79 de 79 verbetes em ordem alfabética." in page.text
    assert "Exibindo 30 de 30 município(s) paraibano(s) de origem tupi." in page.text
    assert "Rio Tinto, Baía da Traição e Marcação" in page.text
    assert "kunhãtã&#39;ĩ" in page.text or "kunhãtã'ĩ" in page.text
    assert "apŷaba" in page.text
    assert "Mamanguape" in page.text

    # HTMX parcial para vocabulário
    htmx_vocab = client.get(
        "/dicionario?q=camarao&categoria=O+nome+do+povo",
        headers={"HX-Request": "true", "HX-Target": "tupi-vocab-results"},
    )
    assert htmx_vocab.status_code == 200
    assert "potĩ" in htmx_vocab.text
    assert "potigûara" in htmx_vocab.text
    assert "Nomes de lugares da Paraíba" not in htmx_vocab.text

    # HTMX parcial para lugares
    htmx_places = client.get(
        "/dicionario?lugar_q=camarao",
        headers={"HX-Request": "true", "HX-Target": "tupi-places-results"},
    )
    assert htmx_places.status_code == 200
    assert "Pitimbu" in htmx_places.text
    assert "Potimbura" in htmx_places.text

    # Mensagens amigáveis quando não há resultados
    empty_vocab = client.get("/dicionario?q=termoinexistente999")
    assert empty_vocab.status_code == 200
    assert "Nenhum verbete encontrado" in empty_vocab.text

    empty_place = client.get("/dicionario?lugar_q=Rio+Tinto")
    assert empty_place.status_code == 200
    assert "Nenhum município encontrado" in empty_place.text

    # Validação de limite de tamanho retorna 422 amigável
    too_long = client.get(f"/dicionario?q={'a' * 125}")
    assert too_long.status_code == 422
    assert "no máximo 120 caracteres" in too_long.text
