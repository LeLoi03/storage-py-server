# core/packing_engine.py
import logging
from typing import List, Dict, Optional
from models.data_models import Item as ItemModel, PackingPlan
from ortools.sat.python import cp_model

from .model_builder import CpModelBuilder
from .constraints import ConstraintManager
from .objectives import ObjectiveManager
from .solution_processor import SolutionProcessor

logger = logging.getLogger(__name__)

class PackingEngine:
    """
    The core class that orchestrates the packing process by coordinating
    model building, constraint application, optimization, and result processing.
    """

    def find_packing_solution(self, items: List[ItemModel], bin_config: dict, optimization_weights: Optional[Dict[str, int]] = None) -> List[PackingPlan]:
        if not items:
            logger.info("No items provided for packing. Returning empty plan.")
            return []

        builder = CpModelBuilder(items, bin_config)
        model = builder.model
        item_vars = builder.item_vars
        num_items = len(items)

        constraint_adder = ConstraintManager()
        constraint_adder.add_no_overlap_constraints(model, item_vars, num_items)
        constraint_adder.add_physical_constraints(model, item_vars, items)

        objective_setter = ObjectiveManager(optimization_weights)
        objective_vars = objective_setter.add_optimization_objectives(model, item_vars, items, builder.bin_dims)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 45.0
        solver.parameters.num_workers = 4
        status = solver.Solve(model)

        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            logger.info(f"OR-Tools found a feasible solution for bin '{bin_config['name']}'.")
            processor = SolutionProcessor()
            plan = processor.process(
                solver=solver,
                items=items,
                bin_dims=builder.bin_dims,
                item_vars=item_vars,
                objective_vars=objective_vars,
                objective_manager=objective_setter
            )
            return [plan]
        else:
            logger.warning(f"OR-Tools could not find a solution for bin '{bin_config['name']}'. Status: {solver.StatusName(status)}")
            return []

    def generate_packing_candidates(self, items: List[ItemModel], bin_config: dict, optimization_weights: Optional[Dict[str, int]] = None) -> List[PackingPlan]:
        internal_bin_config = {
            "name": bin_config.get("name", "default_bin"),
            "width": bin_config["width"],
            "height": bin_config["height"],
            "depth": bin_config["depth"]
        }
        return self.find_packing_solution(items, internal_bin_config, optimization_weights)