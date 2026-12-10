"""Configuração de logs estruturados com redação automática de dados sensíveis."""

import logging
import re

SENSITIVE_PATTERNS = [
    (
        re.compile(r"(password|senha|token|secret|authorization|cookie)=([^&\s,;]+)", re.I),
        r"\1=[REDACTED]",
    ),
    (
        re.compile(r'("(?:password|senha|token|secret)"\s*:\s*")([^"]*)(")', re.I),
        r"\1[REDACTED]\3",
    ),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.I), r"\1[REDACTED]"),
    (re.compile(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)"), "[EMAIL_REDACTED]"),
]


class SensitiveDataFilter(logging.Filter):
    """Remove credenciais, tokens e endereços de e-mail das mensagens de log."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pattern, replacement in SENSITIVE_PATTERNS:
            msg = pattern.sub(replacement, msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging(debug: bool = False) -> logging.Logger:
    """Configura o logger principal da aplicação sem expor segredos ou PII."""
    level = logging.DEBUG if debug else logging.INFO
    logger = logging.getLogger("nheengatupi")
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(SensitiveDataFilter())
        logger.addHandler(handler)
    return logger
