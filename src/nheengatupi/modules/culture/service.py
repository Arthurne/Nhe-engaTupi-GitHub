"""Serviço de regras de negócio para história e cultura indígena (US03)."""

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import ConflictError, NotFoundError
from nheengatupi.modules.culture.models import CulturalArticle
from nheengatupi.modules.culture.repository import CultureRepository
from nheengatupi.modules.culture.schemas import CulturalArticleDraftInput


class CultureService:
    """Orquestra consulta responsável e cadastro em rascunho de artigos culturais."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._repo = CultureRepository(db)
        self._include_demo = settings.enable_demo_content

    def list_articles(self) -> list[CulturalArticle]:
        """Retorna conteúdos histórico-culturais publicados e validados."""
        return self._repo.list_public_articles(include_demo=self._include_demo)

    def get_article(self, slug: str) -> CulturalArticle:
        """Retorna artigo cultural validado para leitura ou 404 se indisponível."""
        article = self._repo.get_public_article_by_slug(slug, include_demo=self._include_demo)
        if article is None:
            raise NotFoundError("Conteúdo histórico-cultural não encontrado ou ainda em validação.")
        return article

    def create_draft(self, payload: CulturalArticleDraftInput) -> CulturalArticle:
        """Cadastra novo artigo em estado Rascunho sem publicação automática."""
        if self._repo.get_by_slug_any_status(payload.slug) is not None:
            raise ConflictError("Já existe um conteúdo cultural cadastrado com este slug.")
        article = self._repo.create_draft_article(
            slug=payload.slug,
            title=payload.title.strip(),
            summary=payload.summary.strip(),
            body_text=payload.body_text.strip(),
            cultural_region_or_people=(
                payload.cultural_region_or_people.strip()
                if payload.cultural_region_or_people
                else None
            ),
            source_reference=payload.source_reference.strip(),
            usage_context=payload.usage_context.strip(),
            uncertainty_note=(
                payload.uncertainty_note.strip() if payload.uncertainty_note else None
            ),
            references_list=payload.references_list.strip() if payload.references_list else None,
        )
        self._db.commit()
        return article
