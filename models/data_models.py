# models/data_models.py

from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class Item(BaseModel):
    """
    Represents an individual item with its physical properties and storage-related attributes.
    """
    name: str = Field(..., description="The unique name or identifier of the item.")
    width: float = Field(..., gt=0, description="The width of the item in meters.")
    height: float = Field(..., gt=0, description="The height of the item in meters.")
    depth: float = Field(..., gt=0, description="The depth of the item in meters.")
    weight: float = Field(default=1.0, gt=0, description="The weight of the item in kilograms.")
    max_weight_on_top: float = Field(default=1000.0, ge=0, description="The maximum weight (in kg) that can be placed on top of this item without damage.")
    accessibility_priority: int = Field(default=1, ge=1, le=10, description="Priority for accessibility, where 1 is lowest and 10 is highest. Higher priority items should be easier to access.")

class PlacedItem(BaseModel):
    """
    Represents an item that has been successfully placed within a storage bin,
    including its final position and orientation.
    """
    name: str = Field(..., description="The name of the placed item.")
    position: List[float] = Field(..., min_items=3, max_items=3, description="The [x, y, z] coordinates of the item's bottom-front-left corner.")
    original_dimensions: List[float] = Field(..., min_items=3, max_items=3, description="The original [width, height, depth] of the item before rotation.")
    dimensions_after_rotation: List[float] = Field(..., min_items=3, max_items=3, description="The [width, height, depth] of the item after applying rotation for placement.")
    rotation_type: int = Field(..., description="An integer representing the type of rotation applied (e.g., 0-5 for 6 possible orientations).")

class PackingPlan(BaseModel):
    """
    Details a specific packing arrangement for a set of items within a given bin.
    """
    bin_dimensions: List[float] = Field(..., min_items=3, max_items=3, description="The [width, height, depth] of the storage bin used for this plan.")
    placed_items: List[PlacedItem] = Field(..., description="A list of items successfully placed within the bin.")
    unfitted_items: List[str] = Field(..., description="A list of names of items that could not be fitted into the bin.")
    volume_utilization: float = Field(..., ge=0, le=1, description="The percentage of the bin's volume utilized by placed items (0.0 to 1.0).")

class CalculationResult(BaseModel):
    """
    Encapsulates the comprehensive result of a storage recommendation calculation,
    including suggested subscriptions and detailed packing plans.
    """
    recommended_subscription: Literal["1m³", "2m³", "Custom"] = Field(..., description="The recommended storage subscription tier.")
    custom_dimensions: Optional[List[float]] = Field(None, min_items=3, max_items=3, description="If 'Custom' subscription is recommended, these are the suggested [width, height, depth] for the custom bin.")
    possible_plans: List[PackingPlan] = Field(..., description="A list of potential packing plans, ordered by preference or efficiency.")