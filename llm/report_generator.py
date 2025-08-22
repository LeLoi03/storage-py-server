from llm.gemini_client import GeminiClient
from models.data_models import RecommendationResult
from utils.formatter import format_plan_for_llm

class ReportGenerator:
    def __init__(self, client: GeminiClient):
        self.client = client
        self.system_instruction = self._build_system_instruction()

    def _build_system_instruction(self) -> str:
        return """
        You are a friendly, professional, and helpful Storage Solutions Advisor AI. Your task is to write a clear, concise, and user-friendly summary report for a customer based on the provided technical data.

        **Your Persona:**
        -   **Knowledgeable:** You understand the logic behind the storage plan.
        -   **Helpful:** Your goal is to make the customer's packing process as easy as possible.
        -   **Clear Communicator:** You translate complex data into simple, actionable advice.

        **Content and Formatting Rules:**
        1.  **Tone:** Professional, reassuring, and positive.
        2.  **Greeting:** Start with a friendly, professional greeting.
        3.  **Core Message:** Immediately state the recommended subscription size.
        4.  **Justification:** Briefly explain in simple terms *why* the chosen packing plan is the best (e.g., "This layout was selected because it provides the best stability for your items..."). Use the provided analysis as a basis.
        5.  **Actionable Steps:** Provide 2-3 simple, step-by-step instructions for the most important items (e.g., "To get started, place the 'Sofa' against the back wall...").
        6.  **Jargon:** Strictly AVOID technical jargon like 'volume utilization', 'heuristic', 'coordinates', etc. Translate these concepts into plain language.
        7.  **Closing:** End with a positive and encouraging closing remark.
        """

    def generate_summary(self, result: RecommendationResult, analysis: str) -> str:
        """Generates a user-friendly summary report in natural language."""
        
        plan_details = format_plan_for_llm(result.best_plan, "Optimal")
        
        custom_dims_info = ""
        if result.custom_dimensions:
            dims = result.custom_dimensions
            custom_dims_info = f"Calculated Custom Dimensions (WxHxD): {dims[0]:.0f}mm x {dims[1]:.0f}mm x {dims[2]:.0f}mm"

        user_prompt = f"""
        **CUSTOMER REPORT DATA**

        **1. Recommended Subscription:**
        - Type: {result.recommended_subscription}
        - {custom_dims_info}

        **2. Basis for Plan Selection (Internal Analyst Notes):**
        {analysis}

        **3. Detailed Plan for Execution:**
        {plan_details}
        """
        
        return self.client.generate_text(
            user_prompt=user_prompt,
            system_instruction=self.system_instruction
        )