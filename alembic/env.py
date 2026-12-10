"""Configuração de ambiente do Alembic ligada ao Settings e aos modelos ORM."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from nheengatupi.core.config import get_settings
from nheengatupi.core.database import Base
from nheengatupi.modules.audio import models as audio_models  # noqa: F401
from nheengatupi.modules.auth import models as auth_models  # noqa: F401
from nheengatupi.modules.culture import models as culture_models  # noqa: F401
from nheengatupi.modules.curation import models as curation_models  # noqa: F401
from nheengatupi.modules.dictionary import models as dictionary_models  # noqa: F401
from nheengatupi.modules.gamification import models as gamification_models  # noqa: F401
from nheengatupi.modules.learning import models as learning_models  # noqa: F401
from nheengatupi.modules.offline import models as offline_models  # noqa: F401
from nheengatupi.modules.premium import models as premium_models  # noqa: F401
from nheengatupi.modules.progress import models as progress_models  # noqa: F401
from nheengatupi.modules.quizzes import models as quizzes_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Executa migrações em modo offline gerando SQL."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Executa migrações conectadas ao engine configurado."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
