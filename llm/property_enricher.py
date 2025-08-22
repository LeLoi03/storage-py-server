import logging
import json
import re # Thêm import regex
from typing import List
from llm.gemini_client import GeminiClient
from models.data_models import Item

logger = logging.getLogger(__name__)

class PropertyEnricher:
    def __init__(self, client: GeminiClient):
        self.client = client
        self.system_instruction = self._build_system_instruction()

    def _build_system_instruction(self) -> str:
        # Cải thiện prompt để rõ ràng hơn nữa
        return """
        You are a data enrichment AI specializing in logistics and physics. Your task is to receive a list of item names and estimate their physical properties based on common sense and real-world knowledge.

        **Task:**
        For each item name provided, estimate its typical weight in kilograms and the maximum weight in kilograms that can be safely placed on top of it (max_weight_on_top).
        - 'weight' is the item's own weight.
        - 'max_weight_on_top' represents its structural integrity. A fragile or non-stackable item (like a TV, glass box, or a thin plank) should have a max_weight_on_top of 0. A sturdy wooden crate can have a high value.

        **Output Format Constraint:**
        You MUST respond ONLY with a single, valid JSON array of objects. Do not include markdown backticks like ```json, explanations, or any other text before or after the JSON array.
        Example:
        [
          {"name": "TV 55 inch", "weight": 15.0, "max_weight_on_top": 0.0},
          {"name": "Sturdy Wooden Box", "weight": 5.0, "max_weight_on_top": 100.0}
        ]
        """

    def enrich_items(self, items: List[Item]) -> List[Item]:
        item_names = [item.name for item in items]
        user_prompt = json.dumps([{"name": name} for name in item_names])

        logger.info(f"Sending item names to Gemini for property enrichment: {item_names}")
        response_text = self.client.generate_text(
            user_prompt=user_prompt,
            system_instruction=self.system_instruction
        )
        logger.debug(f"Raw response from Gemini for property enrichment: {response_text}")

        try:
            # *** LOGIC PARSING MỚI, MẠNH MẼ HƠN ***
            # Tìm kiếm khối JSON trong văn bản trả về
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if not match:
                raise ValueError("No JSON array found in the LLM response.")
            
            json_string = match.group(0)
            enriched_data = json.loads(json_string)
            
            data_map = {item['name']: item for item in enriched_data}
            
            for item in items:
                if item.name in data_map:
                    item.weight = data_map[item.name].get('weight', item.weight)
                    item.max_weight_on_top = data_map[item.name].get('max_weight_on_top', item.max_weight_on_top)
            logger.info("Successfully enriched items with physical properties.")
            return items
        except (json.JSONDecodeError, TypeError, KeyError, ValueError) as e:
            logger.warning(f"Could not parse LLM response for property enrichment: {e}. Using default values.")
            return items