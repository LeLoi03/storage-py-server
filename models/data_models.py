from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class Item(BaseModel):
    name: str
    width: float
    height: float
    depth: float
    # --- CÁC TRƯỜNG MỚI ---
    weight: float = Field(default=1.0, description="Trọng lượng của vật phẩm (kg). Mặc định là 1kg.")
    max_weight_on_top: float = Field(default=1000.0, description="Tải trọng tối đa có thể đặt lên trên vật phẩm này (kg). 0 nghĩa là không thể đặt gì lên.")

class PlacedItem(BaseModel):
    name: str
    position: List[float] = Field(description="[x, y, z]")
    dimensions: List[float] = Field(description="[width, height, depth] sau khi xoay")

class PackingPlan(BaseModel):
    strategy: str
    bin_dimensions: List[float] = Field(description="[W, H, D]")
    placed_items: List[PlacedItem]
    unfitted_items: List[str]
    volume_utilization: float = Field(description="Tỷ lệ phần trăm, ví dụ: 85.5")

class RecommendationResult(BaseModel):
    recommended_subscription: Literal["1m³", "2m³", "Custom"]
    custom_dimensions: Optional[List[float]] = None
    best_plan: PackingPlan

class FinalResponse(BaseModel):
    subscription_recommendation: RecommendationResult
    natural_language_summary: str
