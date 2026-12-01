from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.models import AuthIdentity, User
from app.core.db.pro_interest_models import ProInterest


class ProInterestRepository:
    async def get(
        self,
        session: AsyncSession,
        user_id: UUID,
        campaign: str,
    ) -> ProInterest | None:
        return await session.scalar(
            select(ProInterest).where(
                ProInterest.user_id == user_id,
                ProInterest.campaign == campaign,
            )
        )

    def add(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        campaign: str,
        source: str,
        now: datetime,
    ) -> ProInterest:
        row = ProInterest(
            user_id=user_id,
            campaign=campaign,
            clicks=1,
            first_clicked_at=now,
            last_clicked_at=now,
            last_source=source,
        )
        session.add(row)
        return row

    async def rows_with_users(
        self,
        session: AsyncSession,
        campaign: str,
    ) -> list[tuple[ProInterest, User]]:
        rows = await session.execute(
            select(ProInterest, User)
            .join(User, User.id == ProInterest.user_id)
            .where(ProInterest.campaign == campaign)
            .order_by(ProInterest.last_clicked_at.desc())
        )
        return [(row, user) for row, user in rows.all()]

    async def emails(
        self,
        session: AsyncSession,
        user_ids: list[UUID],
    ) -> dict[UUID, str]:
        if not user_ids:
            return {}
        rows = await session.execute(
            select(AuthIdentity.user_id, AuthIdentity.email)
            .where(
                AuthIdentity.user_id.in_(user_ids),
                AuthIdentity.email.is_not(None),
            )
            .order_by(AuthIdentity.created_at)
        )
        result: dict[UUID, str] = {}
        for user_id, email in rows.all():
            if email and user_id not in result:
                result[user_id] = email
        return result
