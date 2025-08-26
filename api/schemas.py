# api/schemas.py

from pydantic import BaseModel, Field
from typing import List, Optional
from models.data_models import Item, CalculationResult

class OptimizationWeights(BaseModel):
    """
    Defines optional weights for the optimization objectives.
    If not provided, balanced default values will be used.
    """
    accessibility: Optional[int] = Field(None, ge=0, description="Weight for accessibility objective.")
    stability: Optional[int] = Field(None, ge=0, description="Weight for stability objective (placing heavy items low).")
    volume: Optional[int] = Field(None, ge=0, description="Weight for minimizing the overall bounding box volume.")
    floor_area: Optional[int] = Field(None, ge=0, description="Weight for minimizing the floor area used.")

class RecommendationRequest(BaseModel):
    """
    Defines the structure for an incoming recommendation request.
    """
    items: List[Item] = Field(..., description="A list of items to be analyzed.")
    optimizationWeights: Optional[OptimizationWeights] = Field(None, description="Optional weights to customize the optimization strategy.")

RecommendationResponse = CalculationResult