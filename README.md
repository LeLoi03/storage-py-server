# Storage Recommendation Engine

Hệ thống gợi ý gói lưu trữ và kế hoạch sắp xếp tối ưu sử dụng AI (LLM Gemini).

## Cách chạy dự án

1. Cài đặt thư viện:
   ```bash
   pip install -r requirements.txt
   ```
2. Tạo file `.env` và điền GOOGLE_API_KEY của bạn.
3. Chạy server:
   ```bash
   uvicorn main:app --reload
   ```
4. Truy cập Swagger UI tại: http://127.0.0.1:8000/docs

## Ví dụ request body
```json
{
  "items": [
    { "name": "Sofa nhỏ", "width": 1500, "height": 800, "depth": 700 },
    { "name": "Thùng sách", "width": 400, "height": 300, "depth": 300 },
    { "name": "Bàn cafe", "width": 800, "height": 400, "depth": 500 }
  ]
}
```
