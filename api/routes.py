import logging
from fastapi import APIRouter, HTTPException
# Import updated schemas for request and response.
from api.schemas import RecommendationRequest, RecommendationResponse
from services.recommendation_service import RecommendationService
# Explicitly import CalculationResult for clarity in type hints.
from models.data_models import CalculationResult
from utils.scale_weights import scale_weight

logger = logging.getLogger(__name__)

router = APIRouter()
recommendation_service = RecommendationService()


@router.post(
    "/recommendation",
    # The response model is now CalculationResult (via RecommendationResponse).
    response_model=RecommendationResponse,
    summary="Calculate Storage Recommendation",
    description="Receives a list of items (with physical properties) and returns the optimal storage subscription size and possible packing plans."
)
def get_recommendation(request: RecommendationRequest) -> CalculationResult:
    """
    Primary endpoint for calculating storage recommendations.

    - **Receives**: A JSON object containing a list of `items`. Each item must have `name`,
      `width`, `height`, `depth`, and optionally `weight`, `max_weight_on_top`, and `accessibility_priority`.
    - **Returns**: A `CalculationResult` object detailing the recommended subscription and potential packing plans.
    """
    logger.info("Received new recommendation request.")
    logger.info(f"Full incoming request payload:\n{request.model_dump_json(indent=2)}")

    if not request.items:
        logger.warning("Request received with an empty list of items.")
        raise HTTPException(status_code=400, detail="Item list cannot be empty.")

    try:
        ui_weights = request.optimizationWeights.model_dump(exclude_unset=True) if request.optimizationWeights else None
        
        scaled_weights = None
        if ui_weights:
            logger.info(f"Received UI weights: {ui_weights}")
            scaled_weights = {key: scale_weight(key, value) for key, value in ui_weights.items()}
            logger.info(f"Scaled weights for solver: {scaled_weights}")
        else:
            logger.info("No custom optimization weights provided. Using default weights.")

        response = recommendation_service.create_recommendation(
            items=request.items,
            optimization_weights=scaled_weights
        )
        # Add a logical check: if no plans are found, it's still considered a success
        # but a warning is logged. The client (Node.js) will handle this scenario.
        if not response.possible_plans:
            logger.warning(f"Calculation complete, but no valid packing plan was found for the given items.")
        else:
            logger.info(f"Successfully created recommendation. Found {len(response.possible_plans)} possible plan(s).")

        return response

    except ValueError as ve:
        # Catch specific validation errors (e.g., item too tall for custom bin).
        logger.error(f"Validation error during recommendation: {ve}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"An unexpected error occurred while creating recommendation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal server error occurred during calculation.")