from pydantic import BaseModel
from typing import List
from models.data_models import Item, FinalResponse

class RecommendationRequest(BaseModel):
    items: List[Item]

# Response schema sẽ là FinalResponse được import từ data_models
RecommendationResponse = FinalResponse
