from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.v1.deps import get_admin_user, get_pro_interest_service
from app.core.db.models import User
from app.modules.auth.deps import get_current_user_id
from app.modules.pro_interest.schemas import (
    ProInterestAdminRow,
    ProInterestClickIn,
    ProInterestSummaryOut,
)
from app.modules.pro_interest.service import ProInterestService


router = APIRouter()


@router.post("/pro-interest/click", response_model=ProInterestSummaryOut)
async def click_pro_interest(
    payload: ProInterestClickIn,
    user_id: UUID = Depends(get_current_user_id),
    service: ProInterestService = Depends(get_pro_interest_service),
) -> ProInterestSummaryOut:
    return await service.click(user_id, payload.source)


@router.get("/pro-interest/summary", response_model=ProInterestSummaryOut)
async def pro_interest_summary(
    user_id: UUID = Depends(get_current_user_id),
    service: ProInterestService = Depends(get_pro_interest_service),
) -> ProInterestSummaryOut:
    return await service.summary(user_id)


@router.get("/admin/pro-interest", response_model=list[ProInterestAdminRow])
async def admin_pro_interest(
    _admin: User = Depends(get_admin_user),
    service: ProInterestService = Depends(get_pro_interest_service),
) -> list[ProInterestAdminRow]:
    return await service.admin_rows()


@router.get("/admin/pro-interest.csv")
async def admin_pro_interest_csv(
    _admin: User = Depends(get_admin_user),
    service: ProInterestService = Depends(get_pro_interest_service),
) -> Response:
    content = await service.admin_csv()
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                'attachment; filename="pro-interest.csv"'
            )
        },
    )
