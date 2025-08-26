# core/config.py
import os
from dotenv import load_dotenv

# Load environment variables from a .env file.
# This ensures sensitive information like API keys are not hardcoded
# and can be managed externally.
load_dotenv()

# Retrieve the Google API Key from environment variables.
# It's crucial for accessing Google services, e.g., for AI models.
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Define the dimensions for predefined storage subscription bins.
# Dimensions are specified in millimeters (mm) for precision.
SUBSCRIPTION_BINS = {
    "1m³": {
        "name": "1m³",
        "width": 1000,  # 1 meter
        "height": 900,  # 0.9 meters
        "depth": 1000,  # 1 meter
    },
    "2m³": {
        "name": "2m³",
        "width": 2000,  # 2 meters
        "height": 1000, # 1 meter
        "depth": 1000,  # 1 meter
    }
}

# Define the maximum allowable height for custom storage bins.
# This constraint helps in designing practical and manageable custom storage solutions.
CUSTOM_MAX_HEIGHT = 1800.0 # 1.8 meters