import os
from dotenv import load_dotenv

load_dotenv()

# Lấy API Key từ biến môi trường
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Định nghĩa kích thước các gói lưu trữ (đơn vị: mm)
SUBSCRIPTION_BINS = {
    "1m³": {
        "name": "1m³",
        "width": 1000,
        "height": 900,
        "depth": 1000,
    },
    "2m³": {
        "name": "2m³",
        "width": 2000,
        "height": 1800,
        "depth": 1000,
    }
}

# Chiều cao tối đa cho gói Custom
CUSTOM_MAX_HEIGHT = 1800.0
