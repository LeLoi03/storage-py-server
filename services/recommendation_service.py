import logging
from typing import List
from models.data_models import Item, FinalResponse, RecommendationResult
from core.packing_engine import PackingEngine
from core.config import SUBSCRIPTION_BINS, CUSTOM_MAX_HEIGHT
from llm.gemini_client import GeminiClient
from llm.plan_analyzer import PlanAnalyzer
from llm.report_generator import ReportGenerator
import math
from llm.property_enricher import PropertyEnricher # Thêm import mới

logger = logging.getLogger(__name__)

class RecommendationService:
    def __init__(self):
        self.packing_engine = PackingEngine()
        gemini_client = GeminiClient()
        self.plan_analyzer = PlanAnalyzer(gemini_client)
        self.report_generator = ReportGenerator(gemini_client)
        self.property_enricher = PropertyEnricher(gemini_client) # Khởi tạo
        logger.info("RecommendationService initialized.")

    def _calculate_custom_bin(self, items: List[Item]) -> dict:
        """
        Calculates the initial custom bin size based on both the total volume
        and the maximum dimensions of any single item.
        """
        if not items:
            return {"name": "Custom", "width": 0, "height": 0, "depth": 0}

        # 1. Calculate dimensions based on total volume (volume constraint)
        total_volume = sum(item.width * item.height * item.depth for item in items)
        # Increase buffer to 40% to be safer with complex shapes
        required_volume = total_volume * 1.4
        
        height_from_volume = CUSTOM_MAX_HEIGHT
        area = required_volume / height_from_volume if height_from_volume > 0 else 0
        width_from_volume = depth_from_volume = math.sqrt(area) if area > 0 else 0

        # 2. Find the maximum dimensions required by any single item (shape constraint)
        max_item_width = max(item.width for item in items)
        max_item_height = max(item.height for item in items)
        max_item_depth = max(item.depth for item in items)

        # Check for impossible items that exceed the absolute height limit
        if max_item_height > CUSTOM_MAX_HEIGHT:
            logger.error(f"An item with height {max_item_height}mm exceeds the CUSTOM_MAX_HEIGHT of {CUSTOM_MAX_HEIGHT}mm.")
            # This case is logically impossible to pack. We should fail early.
            raise ValueError(f"Không thể xếp vật phẩm cao {max_item_height}mm vào kho có chiều cao tối đa {CUSTOM_MAX_HEIGHT}mm.")

        # 3. The final initial dimensions must satisfy BOTH constraints
        final_width = max(width_from_volume, max_item_width)
        final_height = CUSTOM_MAX_HEIGHT  # Height is fixed
        final_depth = max(depth_from_volume, max_item_depth)

        logger.info(f"Calculated initial custom bin dimensions: {final_width:.0f}x{final_height:.0f}x{final_depth:.0f} "
                    f"(based on max item dims [{max_item_width:.0f}, {max_item_height:.0f}, {max_item_depth:.0f}] "
                    f"and volume estimate)")
                
        return {"name": "Custom", "width": final_width, "height": final_height, "depth": final_depth}

    def create_recommendation(self, items: List[Item]) -> FinalResponse:
        # *** BƯỚC MỚI: LÀM GIÀU DỮ LIỆU ***
        enriched_items = self.property_enricher.enrich_items(items)

        # 1. Thử với gói 1m³
        logger.info("Attempting to pack into 1m³ subscription.")
        bin_1m3_config = SUBSCRIPTION_BINS["1m³"]
        # Sử dụng enriched_items thay vì items
        candidates_1m3 = self.packing_engine.generate_packing_candidates(enriched_items, bin_1m3_config)
        logger.debug(f"Found {len(candidates_1m3)} valid candidates for 1m³ bin.")
        
        if candidates_1m3:
            best_plan_idx, analysis = self.plan_analyzer.analyze_and_select_plan(candidates_1m3)
            best_plan = candidates_1m3[best_plan_idx]
            result = RecommendationResult(recommended_subscription="1m³", best_plan=best_plan)
            summary = self.report_generator.generate_summary(result, analysis)
            logger.info("Recommendation found for 1m³ subscription.")
            return FinalResponse(subscription_recommendation=result, natural_language_summary=summary)

        # 2. Thử với gói 2m³
        logger.info("1m³ failed. Attempting to pack into 2m³ subscription.")
        bin_2m3_config = SUBSCRIPTION_BINS["2m³"]
        candidates_2m3 = self.packing_engine.generate_packing_candidates(items, bin_2m3_config)
        logger.debug(f"Found {len(candidates_2m3)} valid candidates for 2m³ bin.")

        if candidates_2m3:
            best_plan_idx, analysis = self.plan_analyzer.analyze_and_select_plan(candidates_2m3)
            best_plan = candidates_2m3[best_plan_idx]
            result = RecommendationResult(recommended_subscription="2m³", best_plan=best_plan)
            summary = self.report_generator.generate_summary(result, analysis)
            logger.info("Recommendation found for 2m³ subscription.")
            return FinalResponse(subscription_recommendation=result, natural_language_summary=summary)

        # 3. Tính toán gói Custom với logic mới
        logger.info("2m³ failed. Calculating custom subscription with robust logic.")
        try:
            custom_bin_config = self._calculate_custom_bin(items)
        except ValueError as e:
            logger.error(f"Failed to calculate custom bin due to impossible item dimensions: {e}")
            raise Exception(str(e)) from e

        for i in range(5):
            logger.info(f"Attempting custom packing, try #{i+1} with dimensions: "
                        f"{custom_bin_config['width']:.0f}x{custom_bin_config['height']:.0f}x{custom_bin_config['depth']:.0f}")
            
            custom_candidates = self.packing_engine.generate_packing_candidates(items, custom_bin_config)
            logger.debug(f"Found {len(custom_candidates)} valid candidates for custom bin.")
            
            if custom_candidates:
                best_plan_idx, analysis = self.plan_analyzer.analyze_and_select_plan(custom_candidates)
                best_plan = custom_candidates[best_plan_idx]
                
                result = RecommendationResult(
                    recommended_subscription="Custom",
                    custom_dimensions=best_plan.bin_dimensions,
                    best_plan=best_plan
                )
                summary = self.report_generator.generate_summary(result, analysis)
                logger.info(f"Recommendation found for Custom subscription with dimensions {best_plan.bin_dimensions}.")
                return FinalResponse(subscription_recommendation=result, natural_language_summary=summary)
            
            logger.warning(f"Custom packing try #{i+1} failed. Increasing bin width/depth by 10%.")
            custom_bin_config["width"] *= 1.1
            custom_bin_config["depth"] *= 1.1
        
        logger.error("Could not find a suitable packing solution even with a custom bin after 5 attempts.")
        raise Exception("Không thể tìm thấy phương án sắp xếp phù hợp. Vui lòng kiểm tra lại kích thước các vật phẩm, có thể chúng quá lớn hoặc có hình dạng quá phức tạp để xếp cùng nhau.")