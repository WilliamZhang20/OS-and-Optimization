"""Exp 5 — Proportional-share CPU allocation.

Optimum: max sum w_i log(x_i) s.t. sum x_i <= C, 0 <= x_i <= u_i. CVXPY (convex).
Baselines: Round-Robin (equal shares clipped), Weighted-Clipped, Weighted-Iterated (water-filling).
Metric: utility-space gap, since the comparison is on the objective itself.
"""
from __future__ import annotations

import math
import time
from typing import Any

import cvxpy as cp
import numpy as np


EPS = 1e-9


def _utility(weights: list[float], x: list[float]) -> float:
    u = 0.0
    for w, xi in zip(weights, x):
        if xi <= 0:
            return -math.inf
        u += w * math.log(xi)
    return u


def solve_optimum(scenario: dict, time_limit_s: float = 10.0) -> dict[str, Any]:
    w = np.array(scenario["weights"])
    caps = np.array(scenario["caps"])
    C = scenario["C"]
    n = len(w)

    x = cp.Variable(n, nonneg=True)
    objective = cp.Maximize(w @ cp.log(x))
    constraints = [cp.sum(x) <= C, x <= caps, x >= EPS]
    prob = cp.Problem(objective, constraints)
    t0 = time.perf_counter()
    prob.solve()
    wall = time.perf_counter() - t0

    if prob.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
        return {"algorithm": "OPT", "objective": None, "status": prob.status, "wall_time_s": wall}
    return {
        "algorithm": "OPT",
        "objective": float(prob.value),
        "x": [float(v) for v in x.value],
        "status": prob.status,
        "wall_time_s": wall,
    }


# ----------------------------------------------------------------------
# Baselines
# ----------------------------------------------------------------------

def baseline_rr(scenario):
    """Equal share per task, clipped to caps. Excess capacity discarded."""
    w = scenario["weights"]; caps = scenario["caps"]; C = scenario["C"]; n = len(w)
    t0 = time.perf_counter()
    x = [min(C / n, c) for c in caps]
    return {"algorithm": "RR", "objective": _utility(w, x), "x": x,
            "wall_time_s": time.perf_counter() - t0}


def baseline_weighted_clipped(scenario):
    """x_i = min(C * w_i / sum(w), u_i). Doesn't redistribute clipped excess."""
    w = scenario["weights"]; caps = scenario["caps"]; C = scenario["C"]
    t0 = time.perf_counter()
    sw = sum(w)
    x = [min(C * wi / sw, ci) for wi, ci in zip(w, caps)]
    return {"algorithm": "WClip", "objective": _utility(w, x), "x": x,
            "wall_time_s": time.perf_counter() - t0}


def baseline_weighted_iterated(scenario):
    """Iterative water-filling: weighted allocation; saturate tasks at cap; redistribute remainder."""
    w = list(scenario["weights"]); caps = list(scenario["caps"]); C = scenario["C"]
    n = len(w)
    t0 = time.perf_counter()
    x = [0.0] * n
    free = set(range(n))
    remaining = C
    while free and remaining > EPS:
        sw = sum(w[i] for i in free)
        if sw <= 0:
            break
        any_saturated = False
        for i in list(free):
            share = remaining * w[i] / sw
            if x[i] + share >= caps[i] - EPS:
                share = caps[i] - x[i]
                x[i] = caps[i]
                free.discard(i)
                any_saturated = True
            else:
                x[i] += share
        # Recompute remaining: total used so far
        used = sum(x)
        remaining = C - used
        if not any_saturated:
            break
    return {"algorithm": "WIter", "objective": _utility(w, x), "x": x,
            "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "RR": baseline_rr,
    "WClip": baseline_weighted_clipped,
    "WIter": baseline_weighted_iterated,
}
