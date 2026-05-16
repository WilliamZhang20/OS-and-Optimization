"""Exp 1 — Non-preemptive single-core CPU scheduling.

Optimum: min sum w_i * C_i s.t. release times + no overlap. CP-SAT.
Baselines: FCFS, SJF (non-preemptive), HRRN.
All algorithms return: dict(objective, schedule, wall_time_s).
"""
from __future__ import annotations

import time
from typing import Any

from ortools.sat.python import cp_model


def _objective(jobs: list[dict], starts: list[int]) -> int:
    return sum(j["w"] * (starts[i] + j["p"]) for i, j in enumerate(jobs))


# ----------------------------------------------------------------------
# Optimum via CP-SAT
# ----------------------------------------------------------------------

def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    jobs = scenario["jobs"]
    n = len(jobs)
    horizon = sum(j["p"] for j in jobs) + max(j["r"] for j in jobs) + 1

    model = cp_model.CpModel()
    starts = [model.NewIntVar(j["r"], horizon, f"s_{i}") for i, j in enumerate(jobs)]
    ends = [model.NewIntVar(0, horizon + max(j["p"] for j in jobs), f"e_{i}") for i, j in enumerate(jobs)]
    intervals = []
    for i, j in enumerate(jobs):
        iv = model.NewIntervalVar(starts[i], j["p"], ends[i], f"iv_{i}")
        intervals.append(iv)
    model.AddNoOverlap(intervals)
    model.Minimize(sum(j["w"] * ends[i] for i, j in enumerate(jobs)))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "OPT", "objective": None, "bound": None,
                "status": solver.StatusName(status), "wall_time_s": wall}

    schedule = [solver.Value(s) for s in starts]
    return {
        "algorithm": "OPT",
        "objective": int(solver.ObjectiveValue()),
        "bound": int(solver.BestObjectiveBound()),
        "status": solver.StatusName(status),
        "schedule": schedule,
        "wall_time_s": wall,
    }


# ----------------------------------------------------------------------
# Event-driven helper: at each idle moment, picker(ready_queue, t) -> index
# ----------------------------------------------------------------------

def _run_event_driven(jobs: list[dict], picker) -> tuple[int, list[int]]:
    """Returns (objective, start-times list aligned with jobs index)."""
    n = len(jobs)
    starts = [-1] * n
    done = [False] * n
    t = 0
    while not all(done):
        ready = [i for i in range(n) if not done[i] and jobs[i]["r"] <= t]
        if not ready:
            t = min(jobs[i]["r"] for i in range(n) if not done[i])
            continue
        choice = picker(ready, jobs, t)
        starts[choice] = t
        t += jobs[choice]["p"]
        done[choice] = True
    return _objective(jobs, starts), starts


def baseline_fcfs(scenario: dict) -> dict[str, Any]:
    jobs = scenario["jobs"]
    t0 = time.perf_counter()
    obj, starts = _run_event_driven(jobs, lambda r, j, t: min(r, key=lambda i: j[i]["r"]))
    return {"algorithm": "FCFS", "objective": int(obj), "schedule": starts,
            "wall_time_s": time.perf_counter() - t0}


def baseline_sjf(scenario: dict) -> dict[str, Any]:
    jobs = scenario["jobs"]
    t0 = time.perf_counter()
    obj, starts = _run_event_driven(jobs, lambda r, j, t: min(r, key=lambda i: j[i]["p"]))
    return {"algorithm": "SJF", "objective": int(obj), "schedule": starts,
            "wall_time_s": time.perf_counter() - t0}


def baseline_hrrn(scenario: dict) -> dict[str, Any]:
    jobs = scenario["jobs"]
    def pick(r, j, t):
        return max(r, key=lambda i: ((t - j[i]["r"]) + j[i]["p"]) / j[i]["p"])
    t0 = time.perf_counter()
    obj, starts = _run_event_driven(jobs, pick)
    return {"algorithm": "HRRN", "objective": int(obj), "schedule": starts,
            "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "FCFS": baseline_fcfs,
    "SJF": baseline_sjf,
    "HRRN": baseline_hrrn,
}
