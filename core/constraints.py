# core/constraints.py
from typing import List, Dict
from models.data_models import Item as ItemModel
from ortools.sat.python import cp_model
from ortools.sat.python.cp_model import BoolVarT

class ConstraintManager:
    """
    Adds all logical and physical constraints to the CP-SAT model.
    This final version correctly models cascading weight to ensure absolute physical safety.
    """

    def __init__(self):
        self._support_vars: Dict[tuple[int, int], BoolVarT] = {}

    def _define_support_relationship(self, model: cp_model.CpModel, item_vars: Dict, top_item_idx: int, bottom_item_idx: int) -> BoolVarT:
        i, j = top_item_idx, bottom_item_idx
        if (i, j) in self._support_vars:
            return self._support_vars[(i, j)]

        is_supported_by_j = model.NewBoolVar(f'is_{i}_supported_by_{j}')
        
        model.Add(item_vars[i]['z'] == item_vars[j]['end_z']).OnlyEnforceIf(is_supported_by_j)
        model.Add(item_vars[i]['x'] < item_vars[j]['end_x']).OnlyEnforceIf(is_supported_by_j)
        model.Add(item_vars[i]['end_x'] > item_vars[j]['x']).OnlyEnforceIf(is_supported_by_j)
        model.Add(item_vars[i]['y'] < item_vars[j]['end_y']).OnlyEnforceIf(is_supported_by_j)
        model.Add(item_vars[i]['end_y'] > item_vars[j]['y']).OnlyEnforceIf(is_supported_by_j)
        
        self._add_center_of_gravity_constraint(model, item_vars, i, j, is_supported_by_j)

        self._support_vars[(i, j)] = is_supported_by_j
        return is_supported_by_j

    def add_no_overlap_constraints(self, model: cp_model.CpModel, item_vars: Dict, num_items: int):
        for i in range(num_items):
            for j in range(i + 1, num_items):
                b_ix_le_jx = model.NewBoolVar(f'b_{i}_le_{j}_x')
                b_jx_le_ix = model.NewBoolVar(f'b_{j}_le_{i}_x')
                b_iy_le_jy = model.NewBoolVar(f'b_{i}_le_{j}_y')
                b_jy_le_iy = model.NewBoolVar(f'b_{j}_le_{i}_y')
                b_iz_le_jz = model.NewBoolVar(f'b_{i}_le_{j}_z')
                b_jz_le_iz = model.NewBoolVar(f'b_{j}_le_{i}_z')

                model.Add(item_vars[i]['end_x'] <= item_vars[j]['x']).OnlyEnforceIf(b_ix_le_jx)
                model.Add(item_vars[j]['end_x'] <= item_vars[i]['x']).OnlyEnforceIf(b_jx_le_ix)
                model.Add(item_vars[i]['end_y'] <= item_vars[j]['y']).OnlyEnforceIf(b_iy_le_jy)
                model.Add(item_vars[j]['end_y'] <= item_vars[i]['y']).OnlyEnforceIf(b_jy_le_iy)
                model.Add(item_vars[i]['end_z'] <= item_vars[j]['z']).OnlyEnforceIf(b_iz_le_jz)
                model.Add(item_vars[j]['end_z'] <= item_vars[i]['z']).OnlyEnforceIf(b_jz_le_iz)

                model.AddBoolOr([b_ix_le_jx, b_jx_le_ix, b_iy_le_jy, b_jy_le_iy, b_iz_le_jz, b_jz_le_iz])

    def add_physical_constraints(self, model: cp_model.CpModel, item_vars: Dict, items: List[ItemModel]):
        num_items = len(items)
        self._support_vars.clear()
        
        # <<< THAY ĐỔI QUAN TRỌNG: TÁCH BIỆT CÁC RÀNG BUỘC >>>
        # 1. Định nghĩa tất cả các mối quan hệ hỗ trợ có thể có.
        for i in range(num_items):
            for j in range(num_items):
                if i == j: continue
                self._define_support_relationship(model, item_vars, i, j)

        # 2. Áp dụng ràng buộc trọng lực cho mỗi vật.
        for i in range(num_items):
            self._add_support_constraint(model, item_vars, num_items, i)

        # 3. Áp dụng ràng buộc trọng lượng dồn toa cho mỗi vật.
        self._add_cascading_weight_constraint(model, item_vars, items)

    def _add_support_constraint(self, model: cp_model.CpModel, item_vars: Dict, num_items: int, i: int):
        is_on_floor = model.NewBoolVar(f'is_on_floor_{i}')
        model.Add(item_vars[i]['z'] == 0).OnlyEnforceIf(is_on_floor)

        supported_by_j_bools = []
        for j in range(num_items):
            if i == j: continue
            is_supported_by_j = self._support_vars[(i, j)]
            supported_by_j_bools.append(is_supported_by_j)

        model.AddBoolOr([is_on_floor] + supported_by_j_bools)

    def _add_cascading_weight_constraint(self, model: cp_model.CpModel, item_vars: Dict, items: List[ItemModel]):
        """
        Adds the cascading weight capacity constraint for all items.
        This ensures that the total accumulated weight on top of any item
        does not exceed its maximum capacity.
        """
        num_items = len(items)
        total_weight_vars = {}
        max_possible_total_weight = sum(int(item.weight * 1000) for item in items)

        # 1. Create a variable for the total cascading weight for each item.
        # This variable represents the item's own weight PLUS all weight above it.
        for i in range(num_items):
            total_weight_vars[i] = model.NewIntVar(0, max_possible_total_weight, f'total_weight_on_top_of_{i}')

        # 2. Define the "flow" of weight for each item.
        for i in range(num_items):
            item_i_weight = int(items[i].weight * 1000)
            
            # Get the sum of total weights of all items `j` that are DIRECTLY on top of `i`.
            weights_from_items_above = []
            for j in range(num_items):
                if i == j: continue
                
                is_j_on_i = self._support_vars[(j, i)]
                
                # Create an intermediate variable: total_weight_of_j * is_j_on_i
                # This will be total_weight_of_j if j is on i, otherwise 0.
                weight_flow_from_j = model.NewIntVar(0, max_possible_total_weight, f'weight_flow_{j}_to_{i}')
                model.AddMultiplicationEquality(weight_flow_from_j, [total_weight_vars[j], is_j_on_i])
                weights_from_items_above.append(weight_flow_from_j)

            # The main equation: Total weight of `i` = its own weight + sum of total weights from items directly above it.
            model.Add(total_weight_vars[i] == item_i_weight + sum(weights_from_items_above))

        # 3. Apply the final capacity constraint for each item.
        for i in range(num_items):
            max_capacity = int(items[i].max_weight_on_top * 1000)
            
            # The weight ON TOP of item `i` is its total weight MINUS its own weight.
            weight_on_top_of_i = model.NewIntVar(0, max_possible_total_weight, f'weight_on_top_of_{i}')
            model.Add(weight_on_top_of_i == total_weight_vars[i] - int(items[i].weight * 1000))
            
            model.Add(weight_on_top_of_i <= max_capacity)

    def _add_center_of_gravity_constraint(self, model: cp_model.CpModel, item_vars: Dict, top_item_idx: int, bottom_item_idx: int, is_supported_bool: BoolVarT):
        i, j = top_item_idx, bottom_item_idx
        SAFETY_MARGIN = 50 

        cog_x_i_times_2 = 2 * item_vars[i]['x'] + item_vars[i]['dx']
        cog_y_i_times_2 = 2 * item_vars[i]['y'] + item_vars[i]['dy']

        model.Add(cog_x_i_times_2 >= 2 * item_vars[j]['x'] + (2 * SAFETY_MARGIN)).OnlyEnforceIf(is_supported_bool)
        model.Add(cog_y_i_times_2 >= 2 * item_vars[j]['y'] + (2 * SAFETY_MARGIN)).OnlyEnforceIf(is_supported_bool)
        model.Add(cog_x_i_times_2 <= 2 * item_vars[j]['end_x'] - (2 * SAFETY_MARGIN)).OnlyEnforceIf(is_supported_bool)
        model.Add(cog_y_i_times_2 <= 2 * item_vars[j]['end_y'] - (2 * SAFETY_MARGIN)).OnlyEnforceIf(is_supported_bool)

    def get_max_domain(self, var: cp_model.IntVar) -> int:
        return var.Proto().domain[-1]