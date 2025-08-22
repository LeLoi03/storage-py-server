import logging
from fastapi import APIRouter, HTTPException
from api.schemas import RecommendationRequest, RecommendationResponse
from services.recommendation_service import RecommendationService

logger = logging.getLogger(__name__)

router = APIRouter()
recommendation_service = RecommendationService()

@router.post("/recommendation", response_model=RecommendationResponse)
def get_recommendation(request: RecommendationRequest):
    logger.info(f"Received recommendation request with {len(request.items)} items.")
    # Dòng log DEBUG mới: Ghi lại chi tiết các vật phẩm
    logger.debug(f"Incoming items data: {request.model_dump_json(indent=2)}")
    
    if not request.items:
        logger.warning("Request received with an empty list of items.")
        raise HTTPException(status_code=400, detail="Danh sách vật phẩm không được để trống.")
    
    try:
        response = recommendation_service.create_recommendation(request.items)
        logger.info("Successfully created recommendation.")
        return response
    except Exception as e:
        logger.error(f"An unexpected error occurred while creating recommendation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))