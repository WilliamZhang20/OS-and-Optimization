"""Exp 3 — Disk head scheduling.

Optimum: min total seek = open-path 1-D TSP via CP-SAT AddCircuit (with zero-cost return arcs).
Baselines: FCFS, SSTF, SCAN, C-SCAN.
"""
from __future__ import annotations

import time
from typing import Any

from ortools.sat.python import cp_model


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    h0 = scenario["h0"]
    requests = scenario["requests"]
    nodes = [h0] + list(requests)
    n = len(nodes)

    model = cp_model.CpModel()
    arcs = []
    # Real arcs between distinct nodes
    for u in range(n):
        for v in range(n):
            if u == v:
                continue
            if v == 0:
                # Free return arc from any request back to head node
                lit = model.NewBoolVar(f"ret_{u}")
                arcs.append((u, v, lit, 0))
            else:
                lit = model.NewBoolVar(f"a_{u}_{v}")
                cost = abs(nodes[u] - nodes[v])
                arcs.append((u, v, lit, cost))

    model.AddCircuit([(u, v, lit) for u, v, lit, _ in arcs])
    model.Minimize(sum(cost * lit for _, _, lit, cost in arcs))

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
# Baselines — return total seek distance
# ----------------------------------------------------------------------

def _seek(order: list[int], head: int) -> int:
    cur = head
    total = 0
    for x in order:
        total += abs(x - cur)
        cur = x
    return total


def baseline_fcfs(scenario):
    t0 = time.perf_counter()
    seek = _seek(scenario["requests"], scenario["h0"])
    return {"algorithm": "FCFS", "objective": seek, "wall_time_s": time.perf_counter() - t0}


def baseline_sstf(scenario):
    t0 = time.perf_counter()
    remaining = list(scenario["requests"])
    cur = scenario["h0"]
    total = 0
    while remaining:
        nxt = min(remaining, key=lambda x: abs(x - cur))
        total += abs(nxt - cur)
        cur = nxt
        remaining.remove(nxt)
    return {"algorithm": "SSTF", "objective": total, "wall_time_s": time.perf_counter() - t0}


def baseline_scan(scenario):
    """Default direction: upward. Service all higher requests, reverse at max, service rest."""
    t0 = time.perf_counter()
    head = scenario["h0"]
    M = scenario["M"]
    reqs = sorted(scenario["requests"])
    higher = [x for x in reqs if x >= head]
    lower = [x for x in reqs if x < head]
    # Go up to highest higher (or to end of disk if no higher), then sweep lower in reverse
    order = higher + list(reversed(lower))
    seek = _seek(order, head)
    return {"algorithm": "SCAN", "objective": seek, "wall_time_s": time.perf_counter() - t0}


def baseline_cscan(scenario):
    """Default direction: upward. Sweep up; on reaching end, jump back to 0 and continue up."""
    t0 = time.perf_counter()
    head = scenario["h0"]
    M = scenario["M"]
    reqs = sorted(scenario["requests"])
    higher = [x for x in reqs if x >= head]
    lower = [x for x in reqs if x < head]
    order = higher + lower  # after the jump, lower is serviced in ascending order
    # C-SCAN explicitly seeks to end of disk and back; standard accounting:
    # seek = walk through higher to max, then to 0, then walk through lower
    cur = head
    total = 0
    for x in higher:
        total += abs(x - cur)
        cur = x
    if lower:
        # walk to M-1 then jump to 0
        total += abs((M - 1) - cur) + (M - 1)
        cur = 0
        for x in lower:
            total += abs(x - cur)
            cur = x
    return {"algorithm": "C-SCAN", "objective": total, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "FCFS": baseline_fcfs,
    "SSTF": baseline_sstf,
    "SCAN": baseline_scan,
    "C-SCAN": baseline_cscan,
}
