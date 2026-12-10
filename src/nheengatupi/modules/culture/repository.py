"""Repositório SQLAlchemy para artigos histórico-culturais."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from nheengatupi.modules.culture.models import CulturalArticle
from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.shared.enums import ValidationStatus


class CultureRepository:
    """Encapsula leitura e cadastro em rascunho de artigos culturais."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_public_articles(self, *, include_demo: bool = False) -> list[CulturalArticle]:
        """Lista apenas conteúdos culturais validados (ou demonstrativos habilitados)."""
        stmt = select(CulturalArticle).order_by(CulturalArticle.title.asc())
        stmt = apply_public_content_filter(stmt, CulturalArticle, include_demo=include_demo)
        return list(self._db.scalars(stmt).all())

    def get_public_article_by_slug(
        self,
        slug: str,
        *,
        include_demo: bool = False,
    ) -> CulturalArticle | None:
        """Retorna artigo cultural visível publicamente pelo slug."""
        stmt = select(CulturalArticle).where(CulturalArticle.slug == slug)
        stmt = apply_public_content_filter(stmt, CulturalArticle, include_demo=include_demo)
        return self._db.scalar(stmt)

    def get_by_slug_any_status(self, slug: str) -> CulturalArticle | None:
        """Verifica existência de slug antes de criar novo rascunho."""
        stmt = select(CulturalArticle).where(CulturalArticle.slug == slug)
        return self._db.scalar(stmt)

    def create_draft_article(
        self,
        *,
        slug: str,
        title: str,
        summary: str,
        body_text: str,
        cultural_region_or_people: str | None,
        source_reference: str,
        usage_context: str,
        uncertainty_note: str | None,
        references_list: str | None,
    ) -> CulturalArticle:
        """Cria artigo obrigatoriamente em Rascunho para revisão editorial posterior."""
        article = CulturalArticle(
            slug=slug,
            title=title,
            summary=summary,
            body_text=body_text,
            cultural_region_or_people=cultural_region_or_people,
            source_reference=source_reference,
            usage_context=usage_context,
            uncertainty_note=uncertainty_note,
            references_list=references_list,
            validation_status=ValidationStatus.RASCUNHO,
            validated_by=None,
            validated_at=None,
            is_demo_data=False,
        )
        self._db.add(article)
        self._db.flush()
        return article
