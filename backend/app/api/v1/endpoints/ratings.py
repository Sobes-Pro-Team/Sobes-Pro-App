from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.deps import get_rating_service
from app.modules.auth.deps import get_current_user_id
from app.modules.tests.rating_schemas import RatingProfileOut
from app.modules.tests.rating_service import RatingService


router = APIRouter()


@router.get("/rating/me", response_model=RatingProfileOut)
async def my_rating(
    user_id: UUID = Depends(get_current_user_id),
    service: RatingService = Depends(get_rating_service),
) -> RatingProfileOut:
    return await service.profile(user_id)
