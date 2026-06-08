"""Exp 7 — Filesystem block layout.

Optimum: assign logical blocks to disk positions to minimize seek in a read trace.
Baselines: contiguous-by-file, shuffled allocation, hotness grouping.
"""
from __future__ import annotations

import random
import time
from collections import Counter
from typing import Any

from ortools.sat.python import cp_model


def _seek_for_layout(trace: list[int], h0: int, layout: dict[int, int]) -> int:
    cur = h0
    total = 0
    for block in trace:
        pos = layout[block]
        total += abs(pos - cur)
        cur = pos
    return total


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    n = scenario["n_blocks"]
    trace = scenario["trace"]
    h0 = scenario["h0"]

    model = cp_model.CpModel()
    pos = [model.NewIntVar(0, n - 1, f"pos_{b}") for b in range(n)]
    model.AddAllDifferent(pos)

    terms = []
    first = model.NewIntVar(0, n - 1, "first_seek")
    model.AddAbsEquality(first, pos[trace[0]] - h0)
    terms.append(first)
    for t in range(1, len(trace)):
        dist = model.NewIntVar(0, n - 1, f"d_{t}")
        model.AddAbsEquality(dist, pos[trace[t]] - pos[trace[t - 1]])
        terms.append(dist)
    model.Minimize(sum(terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "OPT", "objective": None, "status": solver.StatusName(status), "wall_time_s": wall}
    layout = {b: int(solver.Value(pos[b])) for b in range(n)}
    return {"algorithm": "OPT", "objective": int(solver.ObjectiveValue()),
            "bound": int(solver.BestObjectiveBound()), "status": solver.StatusName(status),
            "layout": layout, "wall_time_s": wall}


def baseline_contiguous(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    layout = {}
    pos = 0
    for f in scenario["files"]:
        for block in f["blocks"]:
            layout[block] = pos
            pos += 1
    return {"algorithm": "Contig", "objective": _seek_for_layout(scenario["trace"], scenario["h0"], layout),
            "layout": layout, "wall_time_s": time.perf_counter() - t0}


def baseline_first_fit_fragmented(scenario: dict) -> dict[str, Any]:
    """Deterministic fragmented layout: allocation order follows a seeded shuffle."""
    t0 = time.perf_counter()
    blocks = list(range(scenario["n_blocks"]))
    rng = random.Random(scenario["seed"])
    rng.shuffle(blocks)
    layout = {block: pos for pos, block in enumerate(blocks)}
    return {"algorithm": "FragFF", "objective": _seek_for_layout(scenario["trace"], scenario["h0"], layout),
            "layout": layout, "wall_time_s": time.perf_counter() - t0}


def baseline_hotness(scenario: dict) -> dict[str, Any]:
    """Place frequently touched blocks near the initial head position."""
    t0 = time.perf_counter()
    n = scenario["n_blocks"]
    counts = Counter(scenario["trace"])
    positions = sorted(range(n), key=lambda p: abs(p - scenario["h0"]))
    blocks = sorted(range(n), key=lambda b: (-counts[b], b))
    layout = {block: positions[i] for i, block in enumerate(blocks)}
    return {"algorithm": "Hotness", "objective": _seek_for_layout(scenario["trace"], scenario["h0"], layout),
            "layout": layout, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "Contig": baseline_contiguous,
    "FragFF": baseline_first_fit_fragmented,
    "Hotness": baseline_hotness,
}
