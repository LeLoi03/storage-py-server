import os
from google import genai
from google.genai import types
from core.config import GOOGLE_API_KEY

class GeminiClient:
    """
    A client for interacting with the Google Gemini API using the latest google.genai SDK.
    This client handles model configuration, API calls, and error handling.
    """
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        if not GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is not set in the environment variables.")
        
        # Initialize the client using the new SDK standard
        self.client = genai.Client(api_key=GOOGLE_API_KEY)
        self.model_name = model_name
        
        # Note on "Thinking":
        # For Gemini 2.5 models, the "thinking" feature is enabled by default to enhance quality.
        # We do not need to explicitly enable it. To disable it, one would set thinking_budget=0.
        # We will let it run by default for maximum analysis quality.

    def generate_text(self, user_prompt: str, system_instruction: str) -> str:
        """
        Generates text content using the configured Gemini model.

        Args:
            user_prompt: The main prompt/query from the user or application.
            system_instruction: A detailed instruction to guide the model's behavior, role, and output format.

        Returns:
            The generated text response from the model.
        """
        try:
            # Create the configuration object with the system instruction
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                # We can add other parameters like temperature here if needed
                # temperature=0.7 
            )

            # Make the API call using the new client.models.generate_content method
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config=config
            )
            return response.text
        except Exception as e:
            print(f"An error occurred while calling the Gemini API: {e}")
            # Provide a more informative error message for easier debugging
            return f"Error: Could not get a response from the Gemini API. Details: {e}"