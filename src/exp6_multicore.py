"""Exp 6 — Multicore proportional-fair scheduling.

Optimum: min total absolute lag from each periodic task's fluid allocation.
Baselines: global EDF, weighted round-robin, greedy P-Fair.
"""
from __future__ import annotations

import time
from typing import Any

from ortools.sat.python import cp_model


def _demands(tasks: list[dict], horizon: int) -> list[int]:
    return [horizon * task["exec"] // task["period"] for task in tasks]


def _lag_objective(tasks: list[dict], schedule: list[list[int]]) -> int:
    total = 0
    served = [0] * len(tasks)
    for t, running in enumerate(schedule):
        for i in running:
            served[i] += 1
        for i, task in enumerate(tasks):
            lag_scaled = task["period"] * served[i] - task["exec"] * (t + 1)
            total += abs(lag_scaled)
    return total


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    tasks = scenario["tasks"]
    horizon = scenario["horizon"]
    m = scenario["m"]
    n = len(tasks)
    demands = _demands(tasks, horizon)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{t}") for t in range(horizon)] for i in range(n)]
    for t in range(horizon):
        model.Add(sum(x[i][t] for i in range(n)) <= m)
    for i, demand in enumerate(demands):
        model.Add(sum(x[i][t] for t in range(horizon)) == demand)

    terms = []
    for i, task in enumerate(tasks):
        prefix = 0
        for t in range(horizon):
            prefix += x[i][t]
            lag = model.NewIntVar(-task["exec"] * horizon, task["period"] * horizon, f"lag_{i}_{t}")
            abs_lag = model.NewIntVar(0, task["period"] * horizon, f"abs_lag_{i}_{t}")
            model.Add(lag == task["period"] * prefix - task["exec"] * (t + 1))
            model.AddAbsEquality(abs_lag, lag)
            terms.append(abs_lag)
    model.Minimize(sum(terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "OPT", "objective": None, "status": solver.StatusName(status), "wall_time_s": wall}
    schedule = [[i for i in range(n) if solver.Value(x[i][t])] for t in range(horizon)]
    return {"algorithm": "OPT", "objective": int(solver.ObjectiveValue()),
            "bound": int(solver.BestObjectiveBound()), "status": solver.StatusName(status),
            "schedule": schedule, "wall_time_s": wall}


def _run_greedy(scenario: dict, picker) -> dict[str, Any]:
    tasks = scenario["tasks"]
    horizon = scenario["horizon"]
    m = scenario["m"]
    remaining = _demands(tasks, horizon)
    served = [0] * len(tasks)
    schedule: list[list[int]] = []
    for t in range(horizon):
        candidates = [i for i, rem in enumerate(remaining) if rem > 0]
        chosen = picker(tasks, candidates, served, remaining, t, m)
        running = chosen[:m]
        for i in running:
            served[i] += 1
            remaining[i] -= 1
        schedule.append(running)
    return {"objective": _lag_objective(tasks, schedule), "schedule": schedule}


def baseline_edf(scenario: dict) -> dict[str, Any]:
    """Global EDF over implicit-deadline periodic jobs."""
    t0 = time.perf_counter()

    def pick(tasks, candidates, served, remaining, t, m):
        return sorted(candidates, key=lambda i: (((t // tasks[i]["period"]) + 1) * tasks[i]["period"], i))

    r = _run_greedy(scenario, pick)
    return {"algorithm": "GEDF", **r, "wall_time_s": time.perf_counter() - t0}


def baseline_wrr(scenario: dict) -> dict[str, Any]:
    """Weighted round-robin by deficit from total demand share."""
    t0 = time.perf_counter()
    demands = _demands(scenario["tasks"], scenario["horizon"])

    def pick(tasks, candidates, served, remaining, t, m):
        return sorted(candidates, key=lambda i: (served[i] / max(1, demands[i]), i))

    r = _run_greedy(scenario, pick)
    return {"algorithm": "WRR", **r, "wall_time_s": time.perf_counter() - t0}


def baseline_pfair(scenario: dict) -> dict[str, Any]:
    """Greedy P-Fair: run tasks with largest positive fluid-service deficit."""
    t0 = time.perf_counter()

    def pick(tasks, candidates, served, remaining, t, m):
        def deficit(i):
            ideal = tasks[i]["exec"] * (t + 1) / tasks[i]["period"]
            return ideal - served[i]
        return sorted(candidates, key=lambda i: (-deficit(i), i))

    r = _run_greedy(scenario, pick)
    return {"algorithm": "PFair", **r, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "GEDF": baseline_edf,
    "WRR": baseline_wrr,
    "PFair": baseline_pfair,
}
