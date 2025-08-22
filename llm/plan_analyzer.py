import logging
from typing import List, Tuple
from llm.gemini_client import GeminiClient
from models.data_models import PackingPlan
from utils.formatter import format_plan_for_llm
import re

logger = logging.getLogger(__name__)

class PlanAnalyzer:
    def __init__(self, client: GeminiClient):
        self.client = client
        self.system_instruction = self._build_system_instruction()

    def _build_system_instruction(self) -> str:
        return """
        You are an expert AI Logistics and Spatial Optimization Analyst. Your mission is to rigorously analyze multiple packing plans and select the single best option based on a strict set of prioritized criteria. Your analysis must be objective, data-driven, and adhere to the specified output format.

        **Primary Evaluation Criteria (in descending order of importance):**
        1.  **Stability:** This is the most critical factor. A stable plan places larger, heavier items at the bottom, creating a solid foundation. It maximizes the contact surface area between items and avoids creating tall, precarious stacks.
        2.  **Future Usability of Space:** Evaluate the remaining empty space. A superior plan results in a large, contiguous, cuboid-shaped empty volume that is easy to utilize for subsequent items. Fragmented, small, or oddly shaped gaps are highly undesirable.
        3.  **Volume Utilization:** While high utilization is good, it is secondary to stability and usable space. A plan with slightly lower utilization but significantly better stability and future-proof space is the preferred choice.

        **Task:**
        1.  You will be given several packing plans, labeled A, B, C, etc.
        2.  Briefly analyze the pros and cons of each plan according to the criteria above.
        3.  Conclude with your final, definitive selection.

        **Output Format Constraint:**
        You MUST conclude your response with the final selection on a new line in the following exact format:
        FINAL SELECTION: [Letter of the chosen plan]
        """

    def analyze_and_select_plan(self, plans: List[PackingPlan]) -> Tuple[int, str]:
        if not plans:
            return -1, "No valid packing plans were generated."
        if len(plans) == 1:
            logger.info("Only one valid plan found. Selecting it by default.")
            return 0, "Only one valid packing plan was found, so it was selected by default."

        formatted_plans = [format_plan_for_llm(plan, chr(65 + i)) for i, plan in enumerate(plans)]
        user_prompt = "Please analyze the following packing plans and select the best one:\n\n" + "\n".join(formatted_plans)
        
        logger.info(f"Sending {len(plans)} plans to Gemini for analysis.")
        logger.debug(f"Full prompt for plan analysis:\n---PROMPT START---\n{user_prompt}\n---PROMPT END---")

        response_text = self.client.generate_text(
            user_prompt=user_prompt,
            system_instruction=self.system_instruction
        )
        logger.debug(f"Raw response from Gemini for plan analysis:\n---RESPONSE START---\n{response_text}\n---RESPONSE END---")

        match = re.search(r"FINAL SELECTION:\s*([A-Z])", response_text)
        if match:
            selected_char = match.group(1)
            selected_index = ord(selected_char) - 65
            if 0 <= selected_index < len(plans):
                logger.info(f"Gemini selected plan {selected_char} (index {selected_index}).")
                return selected_index, response_text
        
        logger.warning("LLM response did not follow the expected format. Defaulting to the first plan.")
        return 0, response_text