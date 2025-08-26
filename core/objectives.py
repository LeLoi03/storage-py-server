# core/objectives.py
from typing import List, Dict, Optional, Tuple
from models.data_models import Item as ItemModel
from ortools.sat.python import cp_model

# Default weights are used when no custom weights are provided by the user.
DEFAULT_WEIGHT_STABILITY = 100
DEFAULT_WEIGHT_VOLUME = 5
DEFAULT_WEIGHT_FLOOR_AREA = 1
DEFAULT_WEIGHT_ACCESSIBILITY = 500

class ObjectiveManager:
    """
    Defines and adds a normalized, multi-objective optimization function to the model.
    This approach ensures that all objectives are compared on a similar scale,
    making the user-defined weights more intuitive and effective.
    """
    def __init__(self, custom_weights: Optional[Dict[str, int]] = None):
        if custom_weights is None:
            custom_weights = {}
        self.weight_accessibility = custom_weights.get('accessibility', DEFAULT_WEIGHT_ACCESSIBILITY)
        self.weight_stability = custom_weights.get('stability', DEFAULT_WEIGHT_STABILITY)
        self.weight_volume = custom_weights.get('volume', DEFAULT_WEIGHT_VOLUME)
        self.weight_floor_area = custom_weights.get('floor_area', DEFAULT_WEIGHT_FLOOR_AREA)

    def add_optimization_objectives(self, model: cp_model.CpModel, item_vars: Dict, items: List[ItemModel], bin_dims: List[int]):
        num_items = len(items)
        bin_width, bin_depth, bin_height = bin_dims

        # --- Step 1: Create the raw objective variables ---
        # Create utilization variables first, as max_y is needed for the new accessibility calculation.
        raw_volume_obj, raw_floor_area_obj, max_y_var = self._create_utilization_objectives(model, item_vars, num_items, bin_dims)
        
        # Pass max_y_var to the accessibility objective creator.
        raw_accessibility_obj = self._create_accessibility_objective(model, item_vars, items, max_y_var)
        raw_stability_obj = self._create_stability_objective(model, item_vars, items)

        # --- Step 2: Estimate maximum possible values for normalization ---
        max_stability = sum(int(item.weight * 1000) for item in items) * bin_height
        max_floor_area = bin_width * bin_depth
        max_volume = bin_width * bin_depth * bin_height
        # Max accessibility is now harder to estimate perfectly, but this is a safe upper bound.
        max_accessibility = sum(item.accessibility_priority**2 for item in items) * bin_depth

        max_stability = max(max_stability, 1)
        max_floor_area = max(max_floor_area, 1)
        max_volume = max(max_volume, 1)
        max_accessibility = max(max_accessibility, 1)

        # --- Step 3: Create normalized objective variables (scaled to 0-1000) ---
        norm_stability_obj = model.NewIntVar(0, 1000, 'norm_stability_obj')
        model.AddDivisionEquality(norm_stability_obj, raw_stability_obj * 1000, max_stability)

        norm_floor_area_obj = model.NewIntVar(0, 1000, 'norm_floor_area_obj')
        model.AddDivisionEquality(norm_floor_area_obj, raw_floor_area_obj * 1000, max_floor_area)

        norm_volume_obj = model.NewIntVar(0, 1000, 'norm_volume_obj')
        model.AddDivisionEquality(norm_volume_obj, raw_volume_obj * 1000, max_volume)

        norm_accessibility_obj = model.NewIntVar(0, 1000, 'norm_accessibility_obj')
        model.AddDivisionEquality(norm_accessibility_obj, raw_accessibility_obj * 1000, max_accessibility)

        # --- Step 4: Minimize the weighted sum of the NORMALIZED objectives ---
        model.Minimize(
            self.weight_accessibility * norm_accessibility_obj +
            self.weight_stability * norm_stability_obj +
            self.weight_volume * norm_volume_obj +
            self.weight_floor_area * norm_floor_area_obj
        )
        
        # Return all created objective variables for logging
        return {
            "raw_stability": raw_stability_obj, "norm_stability": norm_stability_obj,
            "raw_floor_area": raw_floor_area_obj, "norm_floor_area": norm_floor_area_obj,
            "raw_volume": raw_volume_obj, "norm_volume": norm_volume_obj,
            "raw_accessibility": raw_accessibility_obj, "norm_accessibility": norm_accessibility_obj,
        }

    def _create_stability_objective(self, model: cp_model.CpModel, item_vars: Dict, items: List[ItemModel]):
        objective = model.NewIntVar(0, 10**12, 'raw_stability_objective')
        model.Add(objective == sum(int(items[i].weight * 1000) * item_vars[i]['z'] for i in range(len(items))))
        return objective

    def _create_utilization_objectives(self, model: cp_model.CpModel, item_vars: Dict, num_items: int, bin_dims: List[int]) -> Tuple[cp_model.IntVar, cp_model.IntVar, cp_model.IntVar]:
        max_end_x = model.NewIntVar(0, bin_dims[0], 'max_end_x')
        max_end_y = model.NewIntVar(0, bin_dims[1], 'max_end_y')
        max_end_z = model.NewIntVar(0, bin_dims[2], 'max_end_z')
        model.AddMaxEquality(max_end_x, [item_vars[i]['end_x'] for i in range(num_items)])
        model.AddMaxEquality(max_end_y, [item_vars[i]['end_y'] for i in range(num_items)])
        model.AddMaxEquality(max_end_z, [item_vars[i]['end_z'] for i in range(num_items)])

        floor_area_obj = model.NewIntVar(0, bin_dims[0] * bin_dims[1], 'raw_floor_area_objective')
        model.AddMultiplicationEquality(floor_area_obj, [max_end_x, max_end_y])

        max_possible_volume = bin_dims[0] * bin_dims[1] * bin_dims[2] or 1
        volume_obj = model.NewIntVar(0, max_possible_volume, 'raw_volume_objective')
        model.AddMultiplicationEquality(volume_obj, [floor_area_obj, max_end_z])
        
        return volume_obj, floor_area_obj, max_end_y

    def _create_accessibility_objective(self, model: cp_model.CpModel, item_vars: Dict, items: List[ItemModel], max_y_var: cp_model.IntVar):
        """
        Creates the raw accessibility objective using a DYNAMIC reference point.
        The distance is now calculated from the actual front of the packed items (max_y_var),
        not the fixed edge of the initial bin. This eliminates the "floating cluster" artifact.
        """
        objective = model.NewIntVar(0, 10**12, 'raw_accessibility_objective')
        terms = []
        for i in range(len(items)):
            priority_penalty = items[i].accessibility_priority ** 2
            
            # distance_from_front = max_y_of_packed_items - end_y_of_this_item
            distance_from_front = model.NewIntVar(0, max_y_var.Proto().domain[-1], f'dist_front_{i}')
            model.Add(distance_from_front == max_y_var - item_vars[i]['end_y'])
            
            term = model.NewIntVar(0, 10**10, f'access_term_{i}')
            model.Add(term == priority_penalty * distance_from_front)
            terms.append(term)
        
        model.Add(objective == sum(terms))
        return objective