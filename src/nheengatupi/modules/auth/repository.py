"""Repositório de persistência para usuários, sessões e preferências de privacidade."""

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.auth.models import User, UserPrivacyPreferences, UserSession
from nheengatupi.shared.enums import UserRole
from nheengatupi.shared.mixins import utc_now


class AuthRepository:
    """Encapsula operações SQLAlchemy 2.x do módulo de autenticação."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_user_by_email(self, email: str) -> User | None:
        """Busca usuário ativo pelo e-mail normalizado."""
        stmt = (
            select(User)
            .options(joinedload(User.privacy_preferences))
            .where(User.email == email, User.is_active.is_(True), User.deleted_at.is_(None))
        )
        return self._db.scalar(stmt)

    def get_active_user_by_id(self, user_id: uuid.UUID) -> User | None:
        """Busca usuário ativo por UUID."""
        stmt = (
            select(User)
            .options(joinedload(User.privacy_preferences))
            .where(User.id == user_id, User.is_active.is_(True), User.deleted_at.is_(None))
        )
        return self._db.scalar(stmt)

    def create_user_with_privacy(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str | None = None,
        role: UserRole = UserRole.STUDENT,
    ) -> User:
        """Cria usuário com preferências de privacidade restritas por padrão."""
        user = User(
            email=email,
            display_name=display_name,
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        user.privacy_preferences = UserPrivacyPreferences(
            allow_progress_sharing=False,
            notifications_enabled=False,
        )
        self._db.add(user)
        self._db.flush()
        return user

    def create_session(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> UserSession:
        """Persiste nova sessão autenticada."""
        session_record = UserSession(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self._db.add(session_record)
        self._db.flush()
        return session_record

    def get_valid_session_by_token_hash(self, token_hash: str, now: datetime) -> UserSession | None:
        """Retorna sessão não revogada, não expirada e vinculada a usuário ativo."""
        stmt = (
            select(UserSession)
            .options(joinedload(UserSession.user).joinedload(User.privacy_preferences))
            .where(
                UserSession.token_hash == token_hash,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
        )
        session_record = self._db.scalar(stmt)
        if (
            session_record is None
            or not session_record.user.is_active
            or session_record.user.deleted_at is not None
        ):
            return None
        return session_record

    def revoke_session_by_token_hash(self, token_hash: str) -> None:
        """Revoga uma sessão específica pelo hash do token."""
        stmt = (
            update(UserSession)
            .where(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
        self._db.execute(stmt)

    def revoke_all_user_sessions(self, user_id: uuid.UUID) -> None:
        """Revoga todas as sessões ativas de um usuário."""
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
        self._db.execute(stmt)

    def list_active_sessions_for_user(
        self,
        user_id: uuid.UUID,
        now: datetime,
    ) -> list[UserSession]:
        """Lista sessões ativas (não revogadas e não expiradas) do usuário."""
        stmt = (
            select(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(UserSession.created_at.desc())
        )
        return list(self._db.scalars(stmt).all())

    def get_session_by_id(self, session_id: uuid.UUID) -> UserSession | None:
        """Busca sessão específica por identificador."""
        stmt = select(UserSession).where(UserSession.id == session_id)
        return self._db.scalar(stmt)

    def revoke_session_record(self, session_record: UserSession) -> None:
        """Marca registro de sessão como revogado."""
        if session_record.revoked_at is None:
            session_record.revoked_at = utc_now()
            self._db.flush()

    def update_user_password(self, user: User, new_password_hash: str) -> None:
        """Atualiza hash de senha do usuário."""
        user.password_hash = new_password_hash
        self._db.flush()

    def update_privacy_preferences(
        self,
        user: User,
        *,
        display_name: str | None,
        allow_progress_sharing: bool,
        notifications_enabled: bool,
    ) -> User:
        """Atualiza dados opcionais e preferências de privacidade do usuário."""
        user.display_name = display_name
        if user.privacy_preferences is None:
            user.privacy_preferences = UserPrivacyPreferences(
                user_id=user.id,
                allow_progress_sharing=allow_progress_sharing,
                notifications_enabled=notifications_enabled,
            )
        else:
            user.privacy_preferences.allow_progress_sharing = allow_progress_sharing
            user.privacy_preferences.notifications_enabled = notifications_enabled
        self._db.flush()
        return user

    def anonymize_and_delete_user(self, user: User, unusable_password_hash: str) -> None:
        """Anonimiza dados pessoais, desativa conta e revoga sessões (UE01 / LGPD)."""
        now = utc_now()
        self.revoke_all_user_sessions(user.id)
        user.email = f"deleted-{user.id}@anonymized.invalid"
        user.display_name = None
        user.password_hash = unusable_password_hash
        user.is_active = False
        user.deleted_at = now
        if user.privacy_preferences is not None:
            user.privacy_preferences.allow_progress_sharing = False
            user.privacy_preferences.notifications_enabled = False
        self._db.flush()
