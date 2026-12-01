from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.models import Base


class ProInterest(Base):
    __tablename__ = "pro_interest"
    __table_args__ = (
        UniqueConstraint("user_id", "campaign"),
        Index("ix_pro_interest_campaign_last", "campaign", "last_clicked_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    campaign: Mapped[str] = mapped_column(String(32), default="pro")
    clicks: Mapped[int] = mapped_column(Integer, default=1)
    first_clicked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_clicked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_source: Mapped[str] = mapped_column(String(32), default="profile_card")
