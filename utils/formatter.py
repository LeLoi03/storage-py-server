from models.data_models import PackingPlan

def format_plan_for_llm(plan: PackingPlan, plan_id: str) -> str:
    """Định dạng một phương án sắp xếp thành chuỗi văn bản cho LLM."""
    header = f"--- PHƯƠNG ÁN {plan_id} (Chiến lược: {plan.strategy}) ---\n"
    utilization = f"Sử dụng thể tích: {plan.volume_utilization:.2f}%\n"
    
    items_details = "Chi tiết sắp xếp:\n"
    for item in plan.placed_items:
        pos = f"({item.position[0]:.0f}, {item.position[1]:.0f}, {item.position[2]:.0f})"
        dims = f"[{item.dimensions[0]:.0f} x {item.dimensions[1]:.0f} x {item.dimensions[2]:.0f}]"
        items_details += f"- {item.name}: vị trí {pos}, kích thước {dims}\n"
        
    return header + utilization + items_details
