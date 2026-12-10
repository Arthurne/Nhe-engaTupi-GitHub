"""Serviço de consulta, filtro por categoria e pesquisa tolerante a acentos/sinais."""

import re
import unicodedata
from dataclasses import dataclass

from nheengatupi.modules.tupi_dictionary.data import (
    PLACE_NAME_ENTRIES,
    SOURCE_METADATA,
    VOCAB_CATEGORIES,
    VOCAB_ENTRIES,
    PlaceNameEntry,
    VocabEntry,
)

MAX_QUERY_LENGTH = 120
_APOSTROPHE_PARENS_RE = re.compile(r"['’`\u02bc(),]")
_HYPHEN_RE = re.compile(r"[-–—]")


def normalize_strict(text: str) -> str:
    """Remove diacríticos e normaliza espaços/caixa mantendo apóstrofos e parênteses."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", without_accents).strip().casefold()


def normalize_loose(text: str) -> str:
    """Remove diacríticos, apóstrofos e parênteses apenas para comparação de busca."""
    strict = normalize_strict(text)
    without_marks = _APOSTROPHE_PARENS_RE.sub("", strict)
    without_hyphens = _HYPHEN_RE.sub(" ", without_marks)
    return re.sub(r"\s+", " ", without_hyphens).strip()


def _matches_query(fields: tuple[str, ...], query: str) -> bool:
    """Verifica correspondência em qualquer campo preservando busca com ou sem sinais."""
    q_strict = normalize_strict(query)
    q_loose = normalize_loose(query)
    if not q_strict and not q_loose:
        return True

    for field in fields:
        if q_strict and q_strict in normalize_strict(field):
            return True
        if q_loose and q_loose in normalize_loose(field):
            return True
    return False


@dataclass(frozen=True)
class VocabLetterGroup:
    """Agrupamento alfabético de verbetes para exibição organizada."""

    letter: str
    entries: list[VocabEntry]


@dataclass(frozen=True)
class TupiDictionaryView:
    """Resultado completo da consulta ao Vocabulário Tupi e Topônimos da Paraíba."""

    query: str
    selected_category: str
    place_query: str
    categories: tuple[str, ...]
    vocab_items: list[VocabEntry]
    vocab_groups: list[VocabLetterGroup]
    total_vocab: int
    total_vocab_catalog: int
    place_items: list[PlaceNameEntry]
    total_places: int
    total_places_catalog: int
    metadata: dict[str, object]
    vocab_error: str | None = None
    place_error: str | None = None


def _group_by_letter(entries: list[VocabEntry]) -> list[VocabLetterGroup]:
    """Agrupa verbetes mantendo a ordem alfabética original do PDF."""
    groups: list[VocabLetterGroup] = []
    current_letter: str | None = None
    current_items: list[VocabEntry] = []

    for entry in entries:
        if entry.letter != current_letter:
            if current_letter is not None:
                groups.append(VocabLetterGroup(letter=current_letter, entries=current_items))
            current_letter = entry.letter
            current_items = [entry]
        else:
            current_items.append(entry)

    if current_letter is not None:
        groups.append(VocabLetterGroup(letter=current_letter, entries=current_items))
    return groups


def search_tupi_dictionary(
    *,
    query: str = "",
    category: str = "",
    place_query: str = "",
) -> TupiDictionaryView:
    """Filtra verbetes da Parte 1 e topônimos da Parte 2 de forma independente."""
    cleaned_q = query.strip()
    cleaned_cat = category.strip()
    cleaned_place_q = place_query.strip()

    vocab_error: str | None = None
    place_error: str | None = None

    if len(cleaned_q) > MAX_QUERY_LENGTH:
        vocab_error = f"O termo de pesquisa deve ter no máximo {MAX_QUERY_LENGTH} caracteres."
        effective_q = ""
    else:
        effective_q = cleaned_q

    if len(cleaned_place_q) > MAX_QUERY_LENGTH:
        place_error = (
            f"O termo de pesquisa de municípios deve ter no máximo {MAX_QUERY_LENGTH} caracteres."
        )
        effective_place_q = ""
    else:
        effective_place_q = cleaned_place_q

    vocab_items = [
        entry
        for entry in VOCAB_ENTRIES
        if (not cleaned_cat or entry.category == cleaned_cat)
        and _matches_query((entry.term_tupi, entry.meaning_pt), effective_q)
    ]

    place_items = [
        place
        for place in PLACE_NAME_ENTRIES
        if _matches_query(
            (place.municipality, place.tupi_elements, place.meaning_pt, place.observation),
            effective_place_q,
        )
    ]

    return TupiDictionaryView(
        query=cleaned_q,
        selected_category=cleaned_cat,
        place_query=cleaned_place_q,
        categories=VOCAB_CATEGORIES,
        vocab_items=vocab_items,
        vocab_groups=_group_by_letter(vocab_items),
        total_vocab=len(vocab_items),
        total_vocab_catalog=len(VOCAB_ENTRIES),
        place_items=place_items,
        total_places=len(place_items),
        total_places_catalog=len(PLACE_NAME_ENTRIES),
        metadata=SOURCE_METADATA,
        vocab_error=vocab_error,
        place_error=place_error,
    )
