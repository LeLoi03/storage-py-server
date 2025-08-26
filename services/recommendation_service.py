# services/recommendation_service.py

import logging
import math
from typing import List, Dict, Any, Optional
from models.data_models import Item, CalculationResult, PlacedItem
from core.packing_engine import PackingEngine
from core.config import SUBSCRIPTION_BINS, CUSTOM_MAX_HEIGHT

logger = logging.getLogger(__name__)

class RecommendationService:
    def __init__(self):
        self.packing_engine = PackingEngine()
        logger.info("RecommendationService initialized.")

    def _calculate_actual_bounding_box(self, placed_items: List[PlacedItem]) -> Dict[str, float]:
        if not placed_items:
            return {"width": 0, "height": 0, "depth": 0}
        max_x, max_y, max_z = 0, 0, 0
        for item in placed_items:
            pos, dims = item.position, item.dimensions_after_rotation
            end_x, end_y, end_z = pos[0] + dims[0], pos[1] + dims[1], pos[2] + dims[2]
            if end_x > max_x: max_x = end_x
            if end_y > max_y: max_y = end_y
            if end_z > max_z: max_z = end_z
        return {"width": math.ceil(max_x), "height": math.ceil(max_z), "depth": math.ceil(max_y)}

    
    def _calculate_custom_bin(self, items: List[Item]) -> Dict[str, Any]:
        if not items:
            return {"name": "Custom", "width": 0, "height": 0, "depth": 0}

        total_floor_area = 0
        max_item_dimension = 0
        for item in items:
            dims = sorted([item.width, item.height, item.depth])
            # Giả định các vật phẩm được đặt để tối thiểu hóa diện tích sàn
            if dims[2] <= CUSTOM_MAX_HEIGHT:
                floor_area = dims[0] * dims[1]
            else:
                floor_area = dims[1] * dims[2]
            total_floor_area += floor_area
            max_item_dimension = max(max_item_dimension, dims[2])

        # Thêm một khoảng đệm cho việc xếp đặt không hiệu quả
        required_floor_area = total_floor_area * 1.3
        side_from_area = math.sqrt(required_floor_area)

        # Cạnh cuối cùng phải đủ lớn để chứa cạnh lớn nhất của vật phẩm lớn nhất
        final_side = max(side_from_area, max_item_dimension)
        
        final_width = math.ceil(final_side)
        final_depth = math.ceil(final_side)
        final_height = CUSTOM_MAX_HEIGHT # Luôn bắt đầu với chiều cao tối đa để tạo sự linh hoạt

        logger.info(f"Calculated robust initial custom bin dimensions (Area-based): {final_width}x{final_depth}x{final_height}")
            
        return {"name": "Custom", "width": final_width, "height": final_height, "depth": final_depth}
  
    def create_recommendation(self, items: List[Item], optimization_weights: Optional[Dict[str, int]] = None) -> CalculationResult:
        logger.info("Attempting to pack into 1m³ subscription.")
        bin_1m3_config = SUBSCRIPTION_BINS["1m³"]
        plans_1m3 = self.packing_engine.generate_packing_candidates(items, bin_1m3_config, optimization_weights)
        if plans_1m3:
            logger.info("Successfully packed into 1m³ bin.")
            return CalculationResult(recommended_subscription="1m³", possible_plans=plans_1m3)

        logger.info("1m³ packing failed. Attempting to pack into 2m³ subscription.")
        bin_2m3_config = SUBSCRIPTION_BINS["2m³"]
        plans_2m3 = self.packing_engine.generate_packing_candidates(items, bin_2m3_config, optimization_weights)
        if plans_2m3:
            logger.info("Successfully packed into 2m³ bin.")
            return CalculationResult(recommended_subscription="2m³", possible_plans=plans_2m3)

        logger.info("2m³ packing failed. Calculating custom subscription.")
        initial_custom_bin_config = self._calculate_custom_bin(items)

        initial_plans = self.packing_engine.generate_packing_candidates(items, initial_custom_bin_config, optimization_weights)

        if not initial_plans:
            logger.error("Could not find a suitable packing solution even with the smart custom bin.")
            return CalculationResult(recommended_subscription="Custom", possible_plans=[])

        return self.refine_custom_plan(initial_plans, items, optimization_weights)

    def refine_custom_plan(self, initial_plans: List[Any], items: List[Item], optimization_weights: Optional[Dict[str, int]] = None) -> CalculationResult:
        logger.info("Initial custom packing successful. Now attempting to shrink the bin.")
        first_successful_plan = initial_plans[0]

        shrunk_dims_mm = self._calculate_actual_bounding_box(first_successful_plan.placed_items)
        
        if shrunk_dims_mm["height"] > CUSTOM_MAX_HEIGHT:
            logger.warning(
                f"Shrinking is not possible as the required height ({shrunk_dims_mm['height']}mm) "
                f"exceeds the maximum allowed height ({CUSTOM_MAX_HEIGHT}mm). "
                f"Using the initial custom plan's dimensions."
            )
            return CalculationResult(
                recommended_subscription="Custom",
                custom_dimensions=first_successful_plan.bin_dimensions,
                possible_plans=initial_plans
            )
        
        shrunk_bin_config = {
            "name": "Custom (Shrunk)",
            "width": shrunk_dims_mm["width"] + 1,
            "height": shrunk_dims_mm["height"] + 1,
            "depth": shrunk_dims_mm["depth"] + 1
        }

        logger.info(f"Shrunk bin calculated to {shrunk_bin_config['width']}x{shrunk_bin_config['depth']}x{shrunk_bin_config['height']}mm. Re-validating packing.")
        
        refined_plans = self.packing_engine.generate_packing_candidates(items, shrunk_bin_config, optimization_weights)
        
        if refined_plans:
            logger.info("SUCCESS: Re-packing in shrunk bin was successful. Using refined dimensions.")
            return CalculationResult(
                recommended_subscription="Custom",
                custom_dimensions=refined_plans[0].bin_dimensions,
                possible_plans=refined_plans
            )
        else:
            logger.warning("Re-packing in shrunk bin failed. Falling back to the initial, safer dimensions.")
            return CalculationResult(
                recommended_subscription="Custom",
                custom_dimensions=first_successful_plan.bin_dimensions,
                possible_plans=initial_plans
            )