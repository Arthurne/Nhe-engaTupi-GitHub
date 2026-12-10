"""Serviço de regras de negócio de autenticação, sessão e privacidade."""

import logging
import secrets
import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationDomainError,
)
from nheengatupi.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from nheengatupi.modules.auth.models import User, UserSession
from nheengatupi.modules.auth.repository import AuthRepository
from nheengatupi.modules.auth.schemas import (
    ChangePasswordInput,
    LoginInput,
    PrivacySettingsInput,
    RegisterInput,
)
from nheengatupi.shared.mixins import utc_now

logger = logging.getLogger("nheengatupi.auth")
_DUMMY_TIMING_HASH = hash_password("dummy-timing-protection")


class AuthService:
    """Coordena cadastro mínimo, login por sessão segura, privacidade e exclusão LGPD."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._settings = settings
        self._repo = AuthRepository(db)

    def register(self, payload: RegisterInput) -> tuple[User, str]:
        """Registra novo usuário após validar consentimento mínimo e unicidade de e-mail."""
        if not payload.privacy_accepted:
            raise ValidationDomainError(
                "É necessário confirmar a leitura da finalidade do uso mínimo de dados."
            )

        existing = self._repo.get_user_by_email(payload.email)
        if existing is not None:
            raise ConflictError("Já existe uma conta cadastrada com este e-mail.")

        user = self._repo.create_user_with_privacy(
            email=payload.email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )
        raw_token = self._issue_session(user)
        self._db.commit()
        logger.info("Conta criada com sucesso user_id=%s", user.id)
        return user, raw_token

    def login(self, payload: LoginInput) -> tuple[User, str]:
        """Autentica usuário com mensagem de erro uniforme e emite sessão revogável."""
        user = self._repo.get_user_by_email(payload.email)
        if user is None:
            # Executa verificação dummy em Argon2 para mitigar enumeração por tempo de resposta.
            verify_password(payload.password, _DUMMY_TIMING_HASH)
            logger.warning("Tentativa de login mal-sucedida.")
            raise AuthenticationError("E-mail ou senha inválidos.")
        if not verify_password(payload.password, user.password_hash):
            logger.warning("Tentativa de login mal-sucedida.")
            raise AuthenticationError("E-mail ou senha inválidos.")

        raw_token = self._issue_session(user)
        self._db.commit()
        logger.info("Sessão iniciada user_id=%s", user.id)
        return user, raw_token

    def resolve_user_from_session_token(self, raw_token: str | None) -> User | None:
        """Resolve o usuário autenticado a partir do cookie de sessão."""
        if not raw_token:
            return None
        token_hash = hash_session_token(raw_token, self._settings.secret_key)
        session_record = self._repo.get_valid_session_by_token_hash(token_hash, utc_now())
        if session_record is None:
            return None
        return session_record.user

    def logout(self, raw_token: str | None) -> None:
        """Encerra e revoga a sessão atual."""
        if not raw_token:
            return
        token_hash = hash_session_token(raw_token, self._settings.secret_key)
        self._repo.revoke_session_by_token_hash(token_hash)
        self._db.commit()

    def list_active_sessions(self, user: User) -> list[UserSession]:
        """Retorna apenas as sessões ativas pertencentes ao usuário autenticado."""
        return self._repo.list_active_sessions_for_user(user.id, utc_now())

    def revoke_user_session(self, user: User, session_id: uuid.UUID) -> None:
        """Revoga uma sessão específica garantindo que pertence ao usuário atual."""
        session_record = self._repo.get_session_by_id(session_id)
        if session_record is None:
            raise NotFoundError("Sessão não encontrada.")
        if session_record.user_id != user.id:
            raise AuthorizationError(
                "Você não tem permissão para gerenciar sessões de outra conta."
            )
        self._repo.revoke_session_record(session_record)
        self._db.commit()
        logger.info("Sessão específica revogada user_id=%s", user.id)

    def revoke_all_sessions(self, user: User) -> None:
        """Revoga todas as sessões ativas do usuário autenticado."""
        self._repo.revoke_all_user_sessions(user.id)
        self._db.commit()
        logger.info("Todas as sessões revogadas user_id=%s", user.id)

    def change_password(self, user: User, payload: ChangePasswordInput) -> str:
        """Atualiza senha após confirmar senha atual e renova sessão."""
        if not verify_password(payload.current_password, user.password_hash):
            raise AuthenticationError("A senha atual informada está incorreta.")
        if payload.new_password != payload.confirm_new_password:
            raise ValidationDomainError("A nova senha e a confirmação não coincidem.")
        if payload.new_password == payload.current_password:
            raise ValidationDomainError("A nova senha deve ser diferente da senha atual.")

        self._repo.update_user_password(user, hash_password(payload.new_password))
        self._repo.revoke_all_user_sessions(user.id)
        new_token = self._issue_session(user)
        self._db.commit()
        logger.info("Senha alterada e sessões anteriores revogadas user_id=%s", user.id)
        return new_token

    def update_privacy_settings(self, user: User, payload: PrivacySettingsInput) -> User:
        """Atualiza preferências individuais de privacidade e nome opcional."""
        updated = self._repo.update_privacy_preferences(
            user,
            display_name=payload.display_name,
            allow_progress_sharing=payload.allow_progress_sharing,
            notifications_enabled=payload.notifications_enabled,
        )
        self._db.commit()
        logger.info("Preferências de privacidade atualizadas user_id=%s", user.id)
        return updated

    def delete_account(self, user: User, confirmation_password: str) -> None:
        """Exclui/anonimiza dados pessoais mediante confirmação de senha (UE01)."""
        if not verify_password(confirmation_password, user.password_hash):
            raise AuthenticationError("Senha incorreta para confirmar a exclusão da conta.")
        unusable_hash = hash_password(secrets.token_urlsafe(48))
        user_id = user.id
        self._repo.anonymize_and_delete_user(user, unusable_hash)
        self._db.commit()
        logger.info("Dados pessoais anonimizados e conta encerrada user_id=%s", user_id)

    def _issue_session(self, user: User) -> str:
        raw_token = generate_session_token()
        token_hash = hash_session_token(raw_token, self._settings.secret_key)
        expires_at = utc_now() + timedelta(hours=self._settings.session_ttl_hours)
        self._repo.create_session(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return raw_token
