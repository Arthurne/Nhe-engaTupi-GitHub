"""Repositório SQLAlchemy para busca no dicionário, frases cotidianas e curadoria."""

import uuid

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.dictionary.models import (
    DictionaryEntry,
    DictionarySearchHistory,
    EverydayPhrase,
)
from nheengatupi.shared.enums import ValidationStatus


class DictionaryRepository:
    """Encapsula consultas paginadas, busca normalizada e administração editorial."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def search_public_entries(
        self,
        *,
        normalized_query: str,
        page: int,
        per_page: int,
        include_demo: bool = False,
    ) -> tuple[list[DictionaryEntry], int]:
        """Busca verbetes publicados com correspondência exata priorizada e paginação."""
        base_stmt = select(DictionaryEntry).options(joinedload(DictionaryEntry.audio))
        base_stmt = apply_public_content_filter(
            base_stmt,
            DictionaryEntry,
            include_demo=include_demo,
        )

        if normalized_query:
            escaped = (
                normalized_query.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            pattern = f"%{escaped}%"
            base_stmt = base_stmt.where(
                or_(
                    DictionaryEntry.normalized_term.like(pattern, escape="\\"),
                    DictionaryEntry.normalized_meaning.like(pattern, escape="\\"),
                )
            )
            exact_priority = case(
                (DictionaryEntry.normalized_term == normalized_query, 0),
                (DictionaryEntry.normalized_meaning == normalized_query, 1),
                else_=2,
            )
            ordered_stmt = base_stmt.order_by(exact_priority.asc(), DictionaryEntry.term_tupi.asc())
        else:
            ordered_stmt = base_stmt.order_by(DictionaryEntry.term_tupi.asc())

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(self._db.scalar(count_stmt) or 0)

        offset = (page - 1) * per_page
        items = list(self._db.scalars(ordered_stmt.offset(offset).limit(per_page)).unique().all())
        return items, total

    def get_public_entry_by_id(
        self,
        entry_id: uuid.UUID,
        *,
        include_demo: bool = False,
    ) -> DictionaryEntry | None:
        """Retorna verbete publicado por ID."""
        stmt = (
            select(DictionaryEntry)
            .options(joinedload(DictionaryEntry.audio))
            .where(DictionaryEntry.id == entry_id)
        )
        stmt = apply_public_content_filter(stmt, DictionaryEntry, include_demo=include_demo)
        return self._db.scalar(stmt)

    def get_entry_any_status(self, entry_id: uuid.UUID) -> DictionaryEntry | None:
        """Busca verbete em qualquer status para revisão editorial."""
        stmt = select(DictionaryEntry).where(DictionaryEntry.id == entry_id)
        return self._db.scalar(stmt)

    def list_entries_for_curation(
        self,
        status_filter: ValidationStatus | None = None,
    ) -> list[DictionaryEntry]:
        """Lista verbetes para administração editorial."""
        stmt = select(DictionaryEntry).order_by(DictionaryEntry.updated_at.desc())
        if status_filter is not None:
            stmt = stmt.where(DictionaryEntry.validation_status == status_filter)
        return list(self._db.scalars(stmt).all())

    def create_draft_entry(
        self,
        *,
        term_tupi: str,
        normalized_term: str,
        meaning_pt: str,
        normalized_meaning: str,
        grammatical_class: str | None,
        example_usage: str | None,
        source_reference: str,
        usage_context: str,
        linguistic_variant: str | None,
        uncertainty_note: str | None,
    ) -> DictionaryEntry:
        """Cria verbete obrigatoriamente em Rascunho preservando grafia original."""
        entry = DictionaryEntry(
            term_tupi=term_tupi,
            normalized_term=normalized_term,
            meaning_pt=meaning_pt,
            normalized_meaning=normalized_meaning,
            grammatical_class=grammatical_class,
            example_usage=example_usage,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
            uncertainty_note=uncertainty_note,
            validation_status=ValidationStatus.RASCUNHO,
            validated_by=None,
            validated_at=None,
            is_demo_data=False,
        )
        self._db.add(entry)
        self._db.flush()
        return entry

    def list_public_phrase_categories(self, *, include_demo: bool = False) -> list[str]:
        """Lista categorias apenas de frases validadas/publicáveis."""
        stmt = select(EverydayPhrase.category).distinct().order_by(EverydayPhrase.category.asc())
        stmt = apply_public_content_filter(stmt, EverydayPhrase, include_demo=include_demo)
        return list(self._db.scalars(stmt).all())

    def list_public_phrases(
        self,
        *,
        category: str | None = None,
        page: int,
        per_page: int,
        include_demo: bool = False,
    ) -> tuple[list[EverydayPhrase], int]:
        """Lista frases cotidianas validadas filtradas por categoria com paginação."""
        base_stmt = select(EverydayPhrase).options(joinedload(EverydayPhrase.audio))
        base_stmt = apply_public_content_filter(
            base_stmt,
            EverydayPhrase,
            include_demo=include_demo,
        )
        if category:
            base_stmt = base_stmt.where(EverydayPhrase.category == category)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(self._db.scalar(count_stmt) or 0)

        ordered_stmt = (
            base_stmt.order_by(EverydayPhrase.category.asc(), EverydayPhrase.phrase_tupi.asc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        items = list(self._db.scalars(ordered_stmt).unique().all())
        return items, total

    def get_phrase_any_status(self, phrase_id: uuid.UUID) -> EverydayPhrase | None:
        """Busca frase em qualquer status para revisão editorial."""
        stmt = select(EverydayPhrase).where(EverydayPhrase.id == phrase_id)
        return self._db.scalar(stmt)

    def list_phrases_for_curation(
        self,
        status_filter: ValidationStatus | None = None,
    ) -> list[EverydayPhrase]:
        """Lista frases para administração editorial."""
        stmt = select(EverydayPhrase).order_by(EverydayPhrase.updated_at.desc())
        if status_filter is not None:
            stmt = stmt.where(EverydayPhrase.validation_status == status_filter)
        return list(self._db.scalars(stmt).all())

    def create_draft_phrase(
        self,
        *,
        category: str,
        phrase_tupi: str,
        translation_pt: str,
        source_reference: str,
        usage_context: str,
        linguistic_variant: str | None,
        uncertainty_note: str | None,
    ) -> EverydayPhrase:
        """Cria frase cotidiana obrigatoriamente em Rascunho."""
        phrase = EverydayPhrase(
            category=category,
            phrase_tupi=phrase_tupi,
            translation_pt=translation_pt,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
            uncertainty_note=uncertainty_note,
            validation_status=ValidationStatus.RASCUNHO,
            validated_by=None,
            validated_at=None,
            is_demo_data=False,
        )
        self._db.add(phrase)
        self._db.flush()
        return phrase

    def record_search_history(self, *, user_id: uuid.UUID, query_text: str) -> None:
        """Salva termo buscado no histórico privado do usuário autenticado."""
        self._db.add(DictionarySearchHistory(user_id=user_id, query_text=query_text))
        self._db.flush()

    def list_recent_searches(self, user_id: uuid.UUID, *, limit: int = 5) -> list[str]:
        """Retorna termos recentes únicos buscados pelo usuário."""
        stmt = (
            select(DictionarySearchHistory.query_text)
            .where(DictionarySearchHistory.user_id == user_id)
            .order_by(DictionarySearchHistory.searched_at.desc())
            .limit(20)
        )
        seen: list[str] = []
        for term in self._db.scalars(stmt).all():
            if term not in seen:
                seen.append(term)
            if len(seen) >= limit:
                break
        return seen
