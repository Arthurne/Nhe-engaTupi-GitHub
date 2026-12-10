"""Serviço de regras de negócio para dicionário Tupi-Português e frases cotidianas."""

import math
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.modules.audio.service import AudioPlaybackInfo, AudioService
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.models import ReportTargetType
from nheengatupi.modules.curation.service import CurationService
from nheengatupi.modules.dictionary.models import DictionaryEntry, EverydayPhrase
from nheengatupi.modules.dictionary.normalization import normalize_search_text
from nheengatupi.modules.dictionary.repository import DictionaryRepository
from nheengatupi.modules.dictionary.schemas import (
    DictionaryEntryDraftInput,
    EditorialStatusTransitionInput,
    EverydayPhraseDraftInput,
)
from nheengatupi.shared.enums import ValidationStatus

DEFAULT_PAGE_SIZE = 10


@dataclass(frozen=True)
class DictionaryEntryView:
    """Verbete exibido com estado de áudio avaliado."""

    entry: DictionaryEntry
    audio_info: AudioPlaybackInfo


@dataclass(frozen=True)
class DictionarySearchResult:
    """Resultado paginado de consulta ao dicionário."""

    query: str
    items: list[DictionaryEntry]
    total: int
    page: int
    total_pages: int
    has_prev: bool
    has_next: bool
    recent_searches: list[str]


@dataclass(frozen=True)
class PhraseItemView:
    """Frase cotidiana exibida com estado seguro de áudio."""

    phrase: EverydayPhrase
    audio_info: AudioPlaybackInfo


@dataclass(frozen=True)
class PhrasesListingResult:
    """Resultado paginado de frases cotidianas por categoria."""

    categories: list[str]
    selected_category: str | None
    items: list[PhraseItemView]
    total: int
    page: int
    total_pages: int
    has_prev: bool
    has_next: bool


class DictionaryService:
    """Orquestra busca tolerante a acentos, frases por categoria e curadoria de conteúdo."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._settings = settings
        self._repo = DictionaryRepository(db)
        self._audio_service = AudioService(db=db, settings=settings)
        self._curation_service = CurationService(db=db)
        self._include_demo = settings.enable_demo_content

    def search_dictionary(
        self,
        *,
        query: str = "",
        page: int = 1,
        per_page: int = DEFAULT_PAGE_SIZE,
        user: User | None = None,
    ) -> DictionarySearchResult:
        """Executa busca tolerante a acentos preservando grafia original dos verbetes."""
        cleaned_query = query.strip()
        if len(cleaned_query) > 120:
            raise ValidationDomainError(
                "O termo de pesquisa é muito longo. Utilize até 120 caracteres."
            )

        normalized_q = normalize_search_text(cleaned_query) if cleaned_query else ""
        requested_page = max(page, 1)
        items, total = self._repo.search_public_entries(
            normalized_query=normalized_q,
            page=requested_page,
            per_page=per_page,
            include_demo=self._include_demo,
        )
        total_pages = max(1, math.ceil(total / per_page)) if total > 0 else 1
        current_page = min(requested_page, total_pages)
        if current_page != requested_page and total > 0:
            items, total = self._repo.search_public_entries(
                normalized_query=normalized_q,
                page=current_page,
                per_page=per_page,
                include_demo=self._include_demo,
            )

        if cleaned_query and user is not None and current_page == 1:
            self._repo.record_search_history(user_id=user.id, query_text=cleaned_query)
            self._db.commit()

        recent = self._repo.list_recent_searches(user.id) if user is not None else []

        return DictionarySearchResult(
            query=cleaned_query,
            items=items,
            total=total,
            page=current_page,
            total_pages=total_pages,
            has_prev=current_page > 1,
            has_next=current_page < total_pages,
            recent_searches=recent,
        )

    def get_entry_detail(self, entry_id: uuid.UUID) -> DictionaryEntryView:
        """Retorna detalhes completos de um verbete validado com estado de áudio."""
        entry = self._repo.get_public_entry_by_id(entry_id, include_demo=self._include_demo)
        if entry is None:
            raise NotFoundError("Verbete não encontrado ou ainda em revisão editorial.")
        audio_info = self._audio_service.evaluate_audio_for_display(
            entry.audio,
            fallback_written_term=entry.term_tupi,
        )
        return DictionaryEntryView(entry=entry, audio_info=audio_info)

    def list_phrases(
        self,
        *,
        category: str | None = None,
        page: int = 1,
        per_page: int = DEFAULT_PAGE_SIZE,
    ) -> PhrasesListingResult:
        """Lista categorias e frases cotidianas validadas com paginação."""
        selected_cat = category.strip() if category and category.strip() else None
        categories = self._repo.list_public_phrase_categories(include_demo=self._include_demo)
        requested_page = max(page, 1)
        rows, total = self._repo.list_public_phrases(
            category=selected_cat,
            page=requested_page,
            per_page=per_page,
            include_demo=self._include_demo,
        )
        total_pages = max(1, math.ceil(total / per_page)) if total > 0 else 1
        current_page = min(requested_page, total_pages)
        if current_page != requested_page and total > 0:
            rows, total = self._repo.list_public_phrases(
                category=selected_cat,
                page=current_page,
                per_page=per_page,
                include_demo=self._include_demo,
            )
        items = [
            PhraseItemView(
                phrase=row,
                audio_info=self._audio_service.evaluate_audio_for_display(
                    row.audio,
                    fallback_written_term=row.phrase_tupi,
                ),
            )
            for row in rows
        ]
        return PhrasesListingResult(
            categories=categories,
            selected_category=selected_cat,
            items=items,
            total=total,
            page=current_page,
            total_pages=total_pages,
            has_prev=current_page > 1,
            has_next=current_page < total_pages,
        )

    def list_curation_items(
        self,
        status_filter: ValidationStatus | None = None,
    ) -> tuple[list[DictionaryEntry], list[EverydayPhrase]]:
        """Retorna verbetes e frases para gestão editorial."""
        entries = self._repo.list_entries_for_curation(status_filter=status_filter)
        phrases = self._repo.list_phrases_for_curation(status_filter=status_filter)
        return entries, phrases

    def create_draft_entry(self, payload: DictionaryEntryDraftInput) -> DictionaryEntry:
        """Cadastra novo verbete em Rascunho mantendo acentos originais."""
        entry = self._repo.create_draft_entry(
            term_tupi=payload.term_tupi,
            normalized_term=normalize_search_text(payload.term_tupi),
            meaning_pt=payload.meaning_pt,
            normalized_meaning=normalize_search_text(payload.meaning_pt),
            grammatical_class=(
                payload.grammatical_class.strip() if payload.grammatical_class else None
            ),
            example_usage=payload.example_usage.strip() if payload.example_usage else None,
            source_reference=payload.source_reference,
            usage_context=payload.usage_context,
            linguistic_variant=(
                payload.linguistic_variant.strip() if payload.linguistic_variant else None
            ),
            uncertainty_note=(
                payload.uncertainty_note.strip() if payload.uncertainty_note else None
            ),
        )
        self._db.commit()
        return entry

    def create_draft_phrase(self, payload: EverydayPhraseDraftInput) -> EverydayPhrase:
        """Cadastra nova frase cotidiana em Rascunho."""
        phrase = self._repo.create_draft_phrase(
            category=payload.category,
            phrase_tupi=payload.phrase_tupi,
            translation_pt=payload.translation_pt,
            source_reference=payload.source_reference,
            usage_context=payload.usage_context,
            linguistic_variant=(
                payload.linguistic_variant.strip() if payload.linguistic_variant else None
            ),
            uncertainty_note=(
                payload.uncertainty_note.strip() if payload.uncertainty_note else None
            ),
        )
        self._db.commit()
        return phrase

    def transition_entry_status(
        self,
        entry_id: uuid.UUID,
        payload: EditorialStatusTransitionInput,
        *,
        reviewer: User,
    ) -> DictionaryEntry:
        """Executa transição editorial em verbete aplicando máquina de 5 estados."""
        entry = self._repo.get_entry_any_status(entry_id)
        if entry is None:
            raise NotFoundError("Verbete não encontrado.")
        self._curation_service.transition_content_status(
            item=entry,
            target_type=ReportTargetType.DICTIONARY_ENTRY,
            target_reference=entry.term_tupi,
            target_status=payload.target_status,
            reviewer=reviewer,
            note=payload.note,
        )
        self._db.commit()
        return entry

    def transition_phrase_status(
        self,
        phrase_id: uuid.UUID,
        payload: EditorialStatusTransitionInput,
        *,
        reviewer: User,
    ) -> EverydayPhrase:
        """Executa transição editorial em frase cotidiana aplicando máquina de 5 estados."""
        phrase = self._repo.get_phrase_any_status(phrase_id)
        if phrase is None:
            raise NotFoundError("Frase cotidiana não encontrada.")
        self._curation_service.transition_content_status(
            item=phrase,
            target_type=ReportTargetType.EVERYDAY_PHRASE,
            target_reference=phrase.phrase_tupi[:200],
            target_status=payload.target_status,
            reviewer=reviewer,
            note=payload.note,
        )
        self._db.commit()
        return phrase
