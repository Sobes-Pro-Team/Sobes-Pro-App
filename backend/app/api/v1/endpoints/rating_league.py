from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.v1.deps import get_league_service
from app.modules.auth.deps import get_current_user_id
from app.modules.rating.schemas import LeagueOptOutIn, LeagueOverviewOut
from app.modules.rating.service import LeagueService


router = APIRouter()


@router.get("/league", response_model=LeagueOverviewOut)
async def league_overview(
    user_id: UUID = Depends(get_current_user_id),
    service: LeagueService = Depends(get_league_service),
) -> LeagueOverviewOut:
    return await service.overview(user_id)


@router.post("/intro-seen", status_code=204)
async def mark_intro_seen(
    user_id: UUID = Depends(get_current_user_id),
    service: LeagueService = Depends(get_league_service),
) -> Response:
    await service.mark_intro_seen(user_id)
    return Response(status_code=204)


@router.patch("/opt-out", status_code=204)
async def set_opt_out(
    payload: LeagueOptOutIn,
    user_id: UUID = Depends(get_current_user_id),
    service: LeagueService = Depends(get_league_service),
) -> Response:
    await service.set_opt_out(user_id, payload.opt_out)
    return Response(status_code=204)
