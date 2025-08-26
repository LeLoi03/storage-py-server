# core/solution_processor.py
import math
import logging
from typing import List, Dict
from models.data_models import Item as ItemModel, PackingPlan, PlacedItem
from ortools.sat.python import cp_model
from utils.rotation_utils import determine_rotation_type
# <<< CHANGE: Import ObjectiveManager for type hinting >>>
from .objectives import ObjectiveManager

logger = logging.getLogger(__name__)

class SolutionProcessor:
    """
    Processes the solver's results, transforms them into a PackingPlan,
    and logs a detailed analysis of the optimization objectives.
    """
    def process(self, solver: cp_model.CpSolver, items: List[ItemModel], bin_dims: List[int], item_vars: Dict, objective_vars: Dict[str, cp_model.IntVar], objective_manager: ObjectiveManager) -> PackingPlan:
        """
        Extracts values from the solved model, builds the PackingPlan object,
        and logs a detailed breakdown of the final objective scores.
        """
        placed_items = []
        total_item_volume = 0
        for i, item in enumerate(items):
            original_dims_whd = [int(item.width), int(item.height), int(item.depth)]
            solved_dims_wdh = [solver.Value(item_vars[i]['dx']), solver.Value(item_vars[i]['dy']), solver.Value(item_vars[i]['dz'])]
            
            solved_dims_whd_for_check = [solved_dims_wdh[0], solved_dims_wdh[2], solved_dims_wdh[1]]
            rotation_type = determine_rotation_type(original_dims_whd, solved_dims_whd_for_check)
            
            solved_pos = [solver.Value(item_vars[i]['x']), solver.Value(item_vars[i]['y']), solver.Value(item_vars[i]['z'])]

            placed_items.append(PlacedItem(
                name=item.name,
                position=[float(p) for p in solved_pos],
                original_dimensions=[float(d) for d in [item.width, item.height, item.depth]],
                dimensions_after_rotation=[float(d) for d in solved_dims_wdh],
                rotation_type=rotation_type
            ))
            total_item_volume += math.prod(solved_dims_wdh)

        bin_volume = math.prod(bin_dims)
        utilization = (total_item_volume / bin_volume) if bin_volume > 0 else 0

        self._log_objective_analysis(solver, objective_vars, objective_manager)

        return PackingPlan(
            bin_dimensions=[float(d) for d in bin_dims],
            placed_items=placed_items,
            unfitted_items=[],
            volume_utilization=utilization
        )

    def _log_objective_analysis(self, solver: cp_model.CpSolver, objective_vars: Dict[str, cp_model.IntVar], objective_manager: ObjectiveManager):
        """
        Logs a detailed breakdown of the final objective scores, showing how the
        final decision was made by the solver.
        """
        logger.info("--- Solver Objective Score Analysis ---")
        
        # Define objectives to analyze
        objectives = ['accessibility', 'stability', 'floor_area', 'volume']
        total_penalty = 0

        for obj_name in objectives:
            weight = getattr(objective_manager, f'weight_{obj_name}')
            raw_var = objective_vars.get(f'raw_{obj_name}')
            norm_var = objective_vars.get(f'norm_{obj_name}')

            if raw_var is None or norm_var is None:
                continue

            raw_value = solver.Value(raw_var)
            norm_value = solver.Value(norm_var)
            penalty = weight * norm_value
            total_penalty += penalty

            log_message = (
                f"  - {obj_name.capitalize():<15}: "
                f"Weight = {weight:<7} | "
                f"Norm Score = {norm_value:<5} | "
                f"Penalty = {penalty:<12} | "
                f"(Raw Value: {raw_value})"
            )
            logger.info(log_message)

        logger.info(f"--- Total Final Penalty Score: {total_penalty} ---")