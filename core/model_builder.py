# core/model_builder.py
from typing import List, Dict
from models.data_models import Item as ItemModel
from ortools.sat.python import cp_model
from itertools import permutations

class CpModelBuilder:
    """
    Builds the core CP-SAT model, creating variables for items and their basic constraints.
    """
    def __init__(self, items: List[ItemModel], bin_config: dict):
        self.items = items
        self.bin_dims = [int(bin_config['width']), int(bin_config['depth']), int(bin_config['height'])]
        self.model = cp_model.CpModel()
        self.item_vars: Dict = {}
        self._create_item_variables()

    def _create_item_variables(self):
        """
        Creates all necessary variables for each item (position, dimension, etc.)
        and adds fundamental constraints like rotation and boundary checks.
        """
        for i, item in enumerate(self.items):
            # Position variables for the item's bottom-front-left corner
            x = self.model.NewIntVar(0, self.bin_dims[0], f'x_{i}')
            y = self.model.NewIntVar(0, self.bin_dims[1], f'y_{i}') # Corresponds to depth
            z = self.model.NewIntVar(0, self.bin_dims[2], f'z_{i}') # Corresponds to height

            # Dimension variables for the item after rotation
            dx = self.model.NewIntVar(0, self.bin_dims[0], f'dx_{i}') # width after rotation
            dy = self.model.NewIntVar(0, self.bin_dims[1], f'dy_{i}') # depth after rotation
            dz = self.model.NewIntVar(0, self.bin_dims[2], f'dz_{i}') # height after rotation

            # End position variables (x + dx, y + dy, z + dz)
            end_x = self.model.NewIntVar(0, self.bin_dims[0], f'end_x_{i}')
            end_y = self.model.NewIntVar(0, self.bin_dims[1], f'end_y_{i}')
            end_z = self.model.NewIntVar(0, self.bin_dims[2], f'end_z_{i}')

            self.item_vars[i] = {'x': x, 'y': y, 'z': z, 'dx': dx, 'dy': dy, 'dz': dz,
                                 'end_x': end_x, 'end_y': end_y, 'end_z': end_z}

            # Link position and dimension variables to end position variables
            self.model.Add(end_x == x + dx)
            self.model.Add(end_y == y + dy)
            self.model.Add(end_z == z + dz)

            # Ensure item dimensions fit within the bin.
            self.model.Add(end_x <= self.bin_dims[0])
            self.model.Add(end_y <= self.bin_dims[1])
            self.model.Add(end_z <= self.bin_dims[2])

            # Allow item rotation
            original_item_dims_wdh = [int(item.width), int(item.depth), int(item.height)]
            unique_permutations = list(set(permutations(original_item_dims_wdh)))
            self.model.AddAllowedAssignments([dx, dy, dz], unique_permutations)