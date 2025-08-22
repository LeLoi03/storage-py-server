import logging
from fastapi import FastAPI
from api.routes import router as recommendation_router

def setup_logging():
    """
    Configures the root logger for the application.
    """
    # Thay đổi level=logging.DEBUG để xem các log chi tiết khi phát triển
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler()] # Log to console
    )
    # Tắt bớt log của các thư viện bên thứ ba để tập trung vào log của ứng dụng
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

# --- Main Application Setup ---
setup_logging() # Gọi hàm cấu hình logging ngay khi ứng dụng khởi chạy

app = FastAPI(
    title="Storage Recommendation Engine",
    description="Một hệ thống thông minh sử dụng AI để gợi ý gói lưu trữ và kế hoạch sắp xếp tối ưu.",
    version="1.0.0"
)

app.include_router(recommendation_router, prefix="/api", tags=["Recommendations"])

@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Welcome to the Storage Recommendation Engine API!"}