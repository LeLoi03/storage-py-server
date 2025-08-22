import logging
from typing import List
from models.data_models import Item as ItemModel, PackingPlan, PlacedItem
from ortools.sat.python import cp_model
from itertools import permutations

logger = logging.getLogger(__name__)

class PackingEngine:
    """
    Lớp lõi chịu trách nhiệm tìm kiếm một phương án sắp xếp hợp lệ
    sử dụng bộ giải CP-SAT của Google OR-Tools, với logic chống chồng chéo 3D được xây dựng thủ công.
    """

    def find_packing_solution(self, items: List[ItemModel], bin_config: dict) -> List[PackingPlan]:
        model = cp_model.CpModel()
        bin_dims = [int(bin_config['width']), int(bin_config['height']), int(bin_config['depth'])]

        item_vars = {}
        for i, item in enumerate(items):
            # Biến vị trí và kích thước
            x = model.NewIntVar(0, bin_dims[0], f'x_{i}')
            y = model.NewIntVar(0, bin_dims[1], f'y_{i}')
            z = model.NewIntVar(0, bin_dims[2], f'z_{i}')
            dx = model.NewIntVar(0, bin_dims[0], f'dx_{i}')
            dy = model.NewIntVar(0, bin_dims[1], f'dy_{i}')
            dz = model.NewIntVar(0, bin_dims[2], f'dz_{i}')
            
            # Biến điểm kết thúc
            end_x = model.NewIntVar(0, bin_dims[0], f'end_x_{i}')
            end_y = model.NewIntVar(0, bin_dims[1], f'end_y_{i}')
            end_z = model.NewIntVar(0, bin_dims[2], f'end_z_{i}')

            item_vars[i] = {'x': x, 'y': y, 'z': z, 'dx': dx, 'dy': dy, 'dz': dz,
                            'end_x': end_x, 'end_y': end_y, 'end_z': end_z}

            # Ràng buộc end == start + size
            model.Add(end_x == x + dx)
            model.Add(end_y == y + dy)
            model.Add(end_z == z + dz)

            # Ràng buộc xoay
            dims = [int(item.width), int(item.height), int(item.depth)]
            unique_permutations = list(set(permutations(dims)))
            model.AddAllowedAssignments([dx, dy, dz], unique_permutations)

        # --- Ràng buộc Không Chồng chéo 3D (Xây dựng thủ công) ---
        # *** ĐÂY LÀ PHẦN SỬA LỖI QUAN TRỌNG NHẤT ***
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                # Tạo 6 biến boolean để biểu diễn 6 khả năng tách biệt
                b_ix_le_jx = model.NewBoolVar(f'b_{i}_le_{j}_x') # i is left of j
                b_jx_le_ix = model.NewBoolVar(f'b_{j}_le_{i}_x') # j is left of i
                b_iy_le_jy = model.NewBoolVar(f'b_{i}_le_{j}_y') # i is below j
                b_jy_le_iy = model.NewBoolVar(f'b_{j}_le_{i}_y') # j is below i
                b_iz_le_jz = model.NewBoolVar(f'b_{i}_le_{j}_z') # i is behind j
                b_jz_le_iz = model.NewBoolVar(f'b_{j}_le_{i}_z') # j is behind i

                # Liên kết các biến boolean với các ràng buộc tương ứng
                model.Add(item_vars[i]['end_x'] <= item_vars[j]['x']).OnlyEnforceIf(b_ix_le_jx)
                model.Add(item_vars[j]['end_x'] <= item_vars[i]['x']).OnlyEnforceIf(b_jx_le_ix)
                model.Add(item_vars[i]['end_y'] <= item_vars[j]['y']).OnlyEnforceIf(b_iy_le_jy)
                model.Add(item_vars[j]['end_y'] <= item_vars[i]['y']).OnlyEnforceIf(b_jy_le_iy)
                model.Add(item_vars[i]['end_z'] <= item_vars[j]['z']).OnlyEnforceIf(b_iz_le_jz)
                model.Add(item_vars[j]['end_z'] <= item_vars[i]['z']).OnlyEnforceIf(b_jz_le_iz)

                # Ràng buộc rằng ít nhất một trong 6 điều kiện phải đúng
                model.AddBoolOr([b_ix_le_jx, b_jx_le_ix, b_iy_le_jy, b_jy_le_iy, b_iz_le_jz, b_jz_le_iz])


# --- RÀNG BUỘC VẬT LÝ MỚI ---
        for i in range(len(items)):
            # Tổng trọng lượng của các vật phẩm đặt TRÊN vật phẩm i
            weights_on_top_of_i = []
            for j in range(len(items)):
                if i == j: continue

                # is_on_top[j][i] = 1 nếu j nằm trên i, ngược lại là 0
                is_on_top = model.NewBoolVar(f'is_on_top_{j}_of_{i}')
                
                # Định nghĩa điều kiện "j nằm trên i":
                # 1. Chân của j (y_j) phải bằng hoặc cao hơn đỉnh của i (end_y_i)
                model.Add(item_vars[j]['y'] >= item_vars[i]['end_y']).OnlyEnforceIf(is_on_top)
                # 2. Hình chiếu X của chúng phải chồng lên nhau
                model.Add(item_vars[j]['x'] < item_vars[i]['end_x']).OnlyEnforceIf(is_on_top)
                model.Add(item_vars[j]['end_x'] > item_vars[i]['x']).OnlyEnforceIf(is_on_top)
                # 3. Hình chiếu Z của chúng phải chồng lên nhau
                model.Add(item_vars[j]['z'] < item_vars[i]['end_z']).OnlyEnforceIf(is_on_top)
                model.Add(item_vars[j]['end_z'] > item_vars[i]['z']).OnlyEnforceIf(is_on_top)

                # Thêm trọng lượng của j vào tổng nếu nó nằm trên i
                weights_on_top_of_i.append(int(items[j].weight) * is_on_top)

            # Ràng buộc: Tổng trọng lượng trên vật phẩm i không được vượt quá giới hạn
            if weights_on_top_of_i:
                 model.Add(sum(weights_on_top_of_i) <= int(items[i].max_weight_on_top))

        # --- MỤC TIÊU TỐI ƯU HÓA ĐỘ ỔN ĐỊNH ---
        # Cố gắng giảm thiểu tổng (trọng lượng * tọa độ y)
        # Điều này sẽ khuyến khích bộ giải đặt các vật nặng xuống thấp
        stability_objective = model.NewIntVar(0, 1000000000, 'stability_objective')
        model.Add(stability_objective == sum(int(items[i].weight) * item_vars[i]['y'] for i in range(len(items))))
        model.Minimize(stability_objective)

        # --- Giải bài toán ---
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 20.0 # Tăng thời gian vì bài toán phức tạp hơn
        status = solver.Solve(model)
        
        # --- Xử lý kết quả ---
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            logger.info(f"OR-Tools found a feasible solution for bin '{bin_config['name']}'.")
            placed_items = []
            total_volume = 0
            for i, item in enumerate(items):
                solved_dims = [solver.Value(item_vars[i]['dx']), solver.Value(item_vars[i]['dy']), solver.Value(item_vars[i]['dz'])]
                placed_items.append(PlacedItem(
                    name=item.name,
                    position=[solver.Value(item_vars[i]['x']), solver.Value(item_vars[i]['y']), solver.Value(item_vars[i]['z'])],
                    dimensions=solved_dims
                ))
                total_volume += solved_dims[0] * solved_dims[1] * solved_dims[2]

            bin_volume = bin_dims[0] * bin_dims[1] * bin_dims[2]
            utilization = (total_volume / bin_volume) * 100 if bin_volume > 0 else 0

            plan = PackingPlan(
                strategy="Google OR-Tools CP-SAT",
                bin_dimensions=[float(d) for d in bin_dims],
                placed_items=placed_items,
                unfitted_items=[],
                volume_utilization=utilization
            )
            return [plan]
        else:
            logger.warning(f"OR-Tools could not find a solution for bin '{bin_config['name']}'. Status: {solver.StatusName(status)}")
            return []

    def generate_packing_candidates(self, items: List[ItemModel], bin_config: dict) -> List[PackingPlan]:
        return self.find_packing_solution(items, bin_config)