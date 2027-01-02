from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings
from app.core.db import Base
from app.modules.catalog import models as catalog_models  # noqa: F401
from app.modules.configuration import models as configuration_models_shared  # noqa: F401
from app.modules.floor import models as floor_models  # noqa: F401
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.organization import configuration_models  # noqa: F401
from app.modules.organization import models as organization_models  # noqa: F401
from app.modules.reservations import models as reservation_models  # noqa: F401

target_metadata = Base.metadata
url = Settings().database_url

if context.is_offline_mode():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
