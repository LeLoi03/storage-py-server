# api/scaling_utils.py

# <<< THAY ĐỔI CUỐI CÙNG: CÂN BẰNG THANG ĐO DỰA TRÊN PHÂN TÍCH >>>
# Các thang đo này được tính toán để bù trừ cho sự chênh lệch tự nhiên
# trong cách tính điểm thô của mỗi chỉ số. Mục tiêu là khi người dùng
# đặt tất cả các thanh trượt ở mức 50, tác động của mỗi chỉ số lên
# quyết định cuối cùng sẽ tương đương nhau.
SCALING_RANGES = {
    # Accessibility có điểm thô nhỏ nhất, nên cần trọng số lớn nhất để có tác động.
    'accessibility': (0, 100, 1, 50000),
    
    # Floor Area có điểm thô ở mức trung bình.
    'floor_area':    (0, 100, 1, 2500),
    
    # Stability có điểm thô rất lớn, nên cần trọng số nhỏ để không lấn át các chỉ số khác.
    'stability':     (0, 100, 1, 35),
    
    # Volume có điểm thô khổng lồ, nên chỉ cần một trọng số rất nhỏ.
    'volume':        (0, 100, 1, 2),
}

def scale_weight(key: str, value: int) -> int:
    """
    Scales a weight from the UI's user-friendly range (e.g., 0-100)
    to the actual range used by the solver's objective function.
    """
    if key not in SCALING_RANGES:
        return value

    min_ui, max_ui, min_actual, max_actual = SCALING_RANGES[key]
    
    if max_ui == min_ui:
        return min_actual

    # Thêm +1 vào min_actual để đảm bảo ngay cả giá trị 0 từ UI cũng có một tác động tối thiểu.
    # Điều này ngăn chặn việc một mục tiêu bị bỏ qua hoàn toàn.
    scaled_value = (min_actual + 1) + (value - min_ui) * (max_actual - min_actual) / (max_ui - min_ui)
    
    return int(round(scaled_value))