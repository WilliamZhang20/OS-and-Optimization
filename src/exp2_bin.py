"""Exp 2 — 1-D bin packing.

Optimum: min # bins via CP-SAT.
Baselines: First-Fit, Best-Fit, First-Fit Decreasing, Buddy.
"""
from __future__ import annotations

import time
from typing import Any

from ortools.sat.python import cp_model


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    items: list[int] = scenario["items"]
    B: int = scenario["B"]
    n = len(items)
    # Tight UB: First-Fit Decreasing
    ub_pack = _ffd(items, B)
    m = ub_pack["bins_used"]
    # Lower bound trick: at least ceil(sum/B)
    lb = -(-sum(items) // B)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{j}") for j in range(m)] for i in range(n)]
    y = [model.NewBoolVar(f"y_{j}") for j in range(m)]

    for i in range(n):
        model.Add(sum(x[i][j] for j in range(m)) == 1)
    for j in range(m):
        model.Add(sum(items[i] * x[i][j] for i in range(n)) <= B * y[j])
    # Symmetry breaking
    for j in range(m - 1):
        model.Add(y[j] >= y[j + 1])
    # Lower-bound hint
    model.Add(sum(y) >= lb)
    model.Minimize(sum(y))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "OPT", "objective": None, "bound": None,
                "status": solver.StatusName(status), "wall_time_s": wall}
    return {
        "algorithm": "OPT",
        "objective": int(solver.ObjectiveValue()),
        "bound": int(solver.BestObjectiveBound()),
        "status": solver.StatusName(status),
        "wall_time_s": wall,
    }


# ----------------------------------------------------------------------
# Baselines
# ----------------------------------------------------------------------

def _first_fit(items, B):
    bins: list[int] = []  # remaining capacity per bin
    for s in items:
        placed = False
        for j in range(len(bins)):
            if bins[j] >= s:
                bins[j] -= s
                placed = True
                break
        if not placed:
            bins.append(B - s)
    return {"bins_used": len(bins)}


def _best_fit(items, B):
    bins: list[int] = []
    for s in items:
        best = -1
        best_rem = B + 1
        for j, rem in enumerate(bins):
            if rem >= s and rem < best_rem:
                best = j
                best_rem = rem
        if best == -1:
            bins.append(B - s)
        else:
            bins[best] -= s
    return {"bins_used": len(bins)}


def _ffd(items, B):
    return _first_fit(sorted(items, reverse=True), B)


def _buddy(items, B):
    """Each item is rounded up to the next power of two (the buddy block size that
    will be allocated for it). The bins remain of capacity B. Padded items larger
    than B occupy a bin alone (modeling fragmentation when the requested block size
    exceeds the bin). Place padded items into bins of capacity B using FFD.
    """
    def next_pow2(x):
        p = 1
        while p < x:
            p <<= 1
        return p

    padded = sorted([next_pow2(max(1, s)) for s in items], reverse=True)
    bins: list[int] = []  # remaining capacity per bin
    for s in padded:
        if s > B:
            bins.append(0)  # oversized padded block: occupies its own bin
            continue
        placed = False
        for j in range(len(bins)):
            if bins[j] >= s:
                bins[j] -= s
                placed = True
                break
        if not placed:
            bins.append(B - s)
    return {"bins_used": len(bins)}


def baseline_ff(scenario):
    t0 = time.perf_counter()
    r = _first_fit(scenario["items"], scenario["B"])
    return {"algorithm": "FF", "objective": r["bins_used"], "wall_time_s": time.perf_counter() - t0}


def baseline_bf(scenario):
    t0 = time.perf_counter()
    r = _best_fit(scenario["items"], scenario["B"])
    return {"algorithm": "BF", "objective": r["bins_used"], "wall_time_s": time.perf_counter() - t0}


def baseline_ffd(scenario):
    t0 = time.perf_counter()
    r = _ffd(scenario["items"], scenario["B"])
    return {"algorithm": "FFD", "objective": r["bins_used"], "wall_time_s": time.perf_counter() - t0}


def baseline_buddy(scenario):
    t0 = time.perf_counter()
    r = _buddy(scenario["items"], scenario["B"])
    return {"algorithm": "Buddy", "objective": r["bins_used"], "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "FF": baseline_ff,
    "BF": baseline_bf,
    "FFD": baseline_ffd,
    "Buddy": baseline_buddy,
}
