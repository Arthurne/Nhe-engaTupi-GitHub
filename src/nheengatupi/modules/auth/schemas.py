"""Schemas Pydantic de validação para cadastro, login, privacidade e exclusão."""

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterInput(BaseModel):
    """Dados mínimos para criação opcional de conta (UE15)."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)
    privacy_accepted: bool = Field(default=False)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        """Normaliza e-mail para minúsculas sem espaços laterais."""
        return str(value).strip().lower()

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str | None) -> str | None:
        """Converte string vazia em None para respeitar campo opcional."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class LoginInput(BaseModel):
    """Credenciais de acesso à conta."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        """Normaliza e-mail para comparação consistente."""
        return str(value).strip().lower()


class PrivacySettingsInput(BaseModel):
    """Preferências revisáveis de privacidade e notificações (UE18, UE24)."""

    display_name: str | None = Field(default=None, max_length=100)
    allow_progress_sharing: bool = False
    notifications_enabled: bool = False

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str | None) -> str | None:
        """Limpa nome opcional."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChangePasswordInput(BaseModel):
    """Alteração segura de senha mediante verificação da senha atual."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str = Field(min_length=8, max_length=128)
