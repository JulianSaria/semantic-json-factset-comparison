import numpy as np
from scipy.optimize import linear_sum_assignment


def build_cost_matrix(entities_primary, entities_secondary, cost_function, model=None):
    N = len(entities_primary)
    M = len(entities_secondary)
    cost_matrix = np.zeros((N, M))
    for i, e1 in enumerate(entities_primary):
        for j, e2 in enumerate(entities_secondary):
            if model is not None:
                cost_matrix[i, j] = cost_function(e1, e2, model)
            else:
                cost_matrix[i, j] = cost_function(e1, e2)
    return cost_matrix


def apply_strategy(cost_func, primary_list, secondary_list, model=None, threshold=0.1):
    """
    Build a cost matrix for the given list of primary and secondary Entities
    and use the Hungarian algorithm to assign matches. Only assignments
    with a cost at or below threshold are accepted.
    Returns: A dictionary mapping primary Entity to the matched secondary Entity.
    """
    if not primary_list or not secondary_list:
        return {}

    cost_matrix = build_cost_matrix(primary_list, secondary_list, cost_func, model)

    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    return {primary_list[i]: secondary_list[j] for i, j in zip(row_ind, col_ind) if cost_matrix[i, j] <= threshold}
