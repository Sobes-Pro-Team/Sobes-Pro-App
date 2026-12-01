import csv
import io
from datetime import datetime, timezone
from uuid import UUID

from app.core.db.connection import Database
from app.modules.pro_interest.repository import ProInterestRepository
from app.modules.pro_interest.schemas import (
    ProInterestAdminRow,
    ProInterestSummaryOut,
)


CAMPAIGN = "pro"


def _is_demo(user) -> bool:
    return bool((user.profile or {}).get("demo"))


class ProInterestService:
    def __init__(self, database: Database) -> None:
        self.db = database
        self.repo = ProInterestRepository()

    async def click(self, user_id: UUID, source: str) -> ProInterestSummaryOut:
        now = datetime.now(timezone.utc)
        source = (source or "profile_card")[:32]
        async with self.db.session() as session:
            row = await self.repo.get(session, user_id, CAMPAIGN)
            if row is None:
                self.repo.add(
                    session,
                    user_id=user_id,
                    campaign=CAMPAIGN,
                    source=source,
                    now=now,
                )
            else:
                row.clicks += 1
                row.last_clicked_at = now
                row.last_source = source
            await session.flush()
            return await self._summary(session, user_id)

    async def summary(self, user_id: UUID) -> ProInterestSummaryOut:
        async with self.db.session() as session:
            return await self._summary(session, user_id)

    async def admin_rows(self) -> list[ProInterestAdminRow]:
        async with self.db.session() as session:
            return await self._admin_rows(session)

    async def admin_csv(self) -> str:
        rows = await self.admin_rows()
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "user_id",
                "display_name",
                "email",
                "direction",
                "grade",
                "clicks",
                "first_clicked_at",
                "last_clicked_at",
                "last_source",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.user_id,
                    row.display_name,
                    row.email or "",
                    row.direction or "",
                    row.grade or "",
                    row.clicks,
                    row.first_clicked_at.isoformat(),
                    row.last_clicked_at.isoformat(),
                    row.last_source,
                ]
            )
        return "\ufeff" + buffer.getvalue()

    async def _summary(self, session, user_id: UUID) -> ProInterestSummaryOut:
        rows = await self.repo.rows_with_users(session, CAMPAIGN)
        users = 0
        clicks = 0
        mine = None
        for row, user in rows:
            if row.user_id == user_id:
                mine = row
            if _is_demo(user):
                continue
            users += 1
            clicks += row.clicks
        return ProInterestSummaryOut(
            users=users,
            clicks=clicks,
            clicked=mine is not None,
            my_clicks=mine.clicks if mine else 0,
        )

    async def _admin_rows(self, session) -> list[ProInterestAdminRow]:
        rows = await self.repo.rows_with_users(session, CAMPAIGN)
        real = [(row, user) for row, user in rows if not _is_demo(user)]
        emails = await self.repo.emails(
            session, [user.id for _, user in real]
        )
        result: list[ProInterestAdminRow] = []
        for row, user in real:
            profile = user.profile or {}
            result.append(
                ProInterestAdminRow(
                    user_id=user.id,
                    display_name=user.display_name or "Пользователь",
                    email=emails.get(user.id),
                    direction=profile.get("direction"),
                    grade=profile.get("grade"),
                    clicks=row.clicks,
                    first_clicked_at=row.first_clicked_at,
                    last_clicked_at=row.last_clicked_at,
                    last_source=row.last_source,
                )
            )
        return result
