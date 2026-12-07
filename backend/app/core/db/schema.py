from app.core.db import rating_models  # noqa: F401  (register metadata)
from app.core.db import pro_interest_models  # noqa: F401  (register metadata)
from app.core.db import email_token_models  # noqa: F401  (register metadata)
from app.core.db.connection import Database
from app.core.db.models import Base


async def ensure_schema(database: Database) -> None:
    async with database.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
