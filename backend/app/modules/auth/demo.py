from uuid import UUID

from app.core.db.connection import Database
from app.core.db.models import User


DEMO_USER_ID = UUID("00000000-0000-0000-0000-0000000000d0")
DEMO_DISPLAY_NAME = "Демо-пользователь"


async def ensure_demo_user(database: Database) -> User:
    """Create the shared guest account used when DEMO_MODE is enabled."""

    async with database.session() as session:
        user = await session.get(User, DEMO_USER_ID)
        if user is None:
            user = User(
                id=DEMO_USER_ID,
                display_name=DEMO_DISPLAY_NAME,
                profile={
                    "demo": True,
                    "onboarded": True,
                    "direction": "Development",
                    "grade": "Junior",
                },
            )
            session.add(user)
            await session.flush()
            return user

        profile = dict(user.profile or {})
        profile.setdefault("demo", True)
        profile.setdefault("onboarded", True)
        profile.setdefault("direction", "Development")
        profile.setdefault("grade", "Junior")
        user.profile = profile
        if not user.display_name:
            user.display_name = DEMO_DISPLAY_NAME
        return user
