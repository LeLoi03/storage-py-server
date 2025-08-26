from typing import List

def determine_rotation_type(original_dims: List[int], solved_dims_whd: List[int]) -> int:
    """
    Compares the solved dimensions (Width, Height, Depth) with permutations of the original dimensions (W, H, D)
    to determine the specific rotation type applied.

    Args:
        original_dims: The item's original dimensions [W, H, D] in mm.
        solved_dims_whd: The item's dimensions after rotation [W, H, D] as determined by the solver, in mm.

    Returns:
        An integer representing the rotation type. -1 if no match (should not happen with valid rotations).
        Mapping: 0: (W, H, D), 1: (W, D, H), 2: (H, W, D), 3: (D, W, H), 4: (H, D, W), 5: (D, H, W).
    """
    w, h, d = original_dims
    solved_tuple = tuple(solved_dims_whd)
    # Map all 6 possible permutations to a unique integer rotation type for consistent interpretation.
    permutations_map = {
        (w, h, d): 0, # Original orientation (Width, Height, Depth)
        (w, d, h): 1, # Rotated around X-axis (Width, Depth, Height)
        (h, w, d): 2, # Rotated around Y-axis (Height, Width, Depth)
        (d, w, h): 3, # Rotated around Y and Z-axis (Depth, Width, Height)
        (h, d, w): 4, # Rotated around X and Z-axis (Height, Depth, Width)
        (d, h, w): 5, # Rotated around Z-axis (Depth, Height, Width)
    }
    return permutations_map.get(solved_tuple, -1)