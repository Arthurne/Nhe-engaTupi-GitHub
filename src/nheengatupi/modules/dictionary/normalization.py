"""Normalização de texto para busca tolerante a acentos sem alterar dados originais."""

import re
import unicodedata


def normalize_search_text(text: str) -> str:
    """Remove marcas diacríticas e normaliza caixa/espaços apenas para indexação e busca."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    collapsed = re.sub(r"\s+", " ", without_accents).strip().casefold()
    return collapsed
