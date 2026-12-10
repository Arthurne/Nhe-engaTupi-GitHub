"""Enumerações compartilhadas entre módulos do domínio Nhe'engaTupi."""

from enum import StrEnum


class UserRole(StrEnum):
    """Perfis de acesso previstos na aplicação."""

    STUDENT = "student"
    CURATOR = "curator"
    ADMIN = "admin"


class ValidationStatus(StrEnum):
    """Estados editoriais obrigatórios para conteúdo linguístico e cultural."""

    RASCUNHO = "rascunho"
    PENDENTE_VALIDACAO = "pendente_validacao"
    VALIDADO = "validado"
    REJEITADO = "rejeitado"
    ARQUIVADO = "arquivado"
