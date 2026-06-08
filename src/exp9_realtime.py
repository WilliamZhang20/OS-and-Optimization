"""Exp 9 — Preemptive real-time scheduling.

Optimum: min missed periodic-job deadlines on one preemptive CPU.
Baselines: EDF, rate-monotonic, deadline-monotonic, least-laxity-first.
"""
from __future__ import annotations

import time
from typing import Any

from ortools.sat.python import cp_model


def _jobs(tasks: list[dict], horizon: int) -> list[dict]:
    jobs = []
    for task in tasks:
        release = 0
        job_no = 0
        while release + task["deadline"] <= horizon:
            jobs.append({
                "task": task["id"],
                "job": job_no,
                "release": release,
                "deadline": release + task["deadline"],
                "exec": task["exec"],
                "period": task["period"],
                "rel_deadline": task["deadline"],
            })
            release += task["period"]
            job_no += 1
    return jobs


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    tasks = scenario["tasks"]
    horizon = scenario["horizon"]
    jobs = _jobs(tasks, horizon)

    baseline_scores = [
        _simulate(scenario, lambda job, rem, t: (job["deadline"], job["release"], job["task"])),
        _simulate(scenario, lambda job, rem, t: (job["period"], job["deadline"], job["task"])),
        _simulate(scenario, lambda job, rem, t: (job["rel_deadline"], job["period"], job["task"])),
        _simulate(scenario, lambda job, rem, t: (job["deadline"] - t - rem, job["deadline"], job["task"])),
    ]
    incumbent = min(baseline_scores)
    if incumbent == 0:
        return {"algorithm": "OPT", "objective": 0, "bound": 0,
                "status": "OPTIMAL", "wall_time_s": 0.0}

    model = cp_model.CpModel()
    x = {}
    for j, job in enumerate(jobs):
        for t in range(job["release"], job["deadline"]):
            x[j, t] = model.NewBoolVar(f"x_{j}_{t}")

    for t in range(horizon):
        runnable = [x[j, t] for j, job in enumerate(jobs) if (j, t) in x]
        if runnable:
            model.Add(sum(runnable) <= 1)

    misses = []
    for j, job in enumerate(jobs):
        miss = model.NewBoolVar(f"miss_{j}")
        complete = model.NewBoolVar(f"complete_{j}")
        served = sum(x[j, t] for t in range(job["release"], job["deadline"]))
        model.Add(miss + complete == 1)
        model.Add(served == job["exec"] * complete)
        misses.append(miss)
    model.Add(sum(misses) <= incumbent)
    model.Minimize(sum(misses))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "OPT", "objective": None, "status": solver.StatusName(status), "wall_time_s": wall}
    return {"algorithm": "OPT", "objective": int(solver.ObjectiveValue()),
            "bound": int(solver.BestObjectiveBound()),
            "status": solver.StatusName(status), "wall_time_s": wall}


def _simulate(scenario: dict, priority) -> int:
    jobs = _jobs(scenario["tasks"], scenario["horizon"])
    remaining = [job["exec"] for job in jobs]
    missed: set[int] = set()
    complete: set[int] = set()

    for t in range(scenario["horizon"]):
        for j, job in enumerate(jobs):
            if j not in complete and j not in missed and job["deadline"] <= t and remaining[j] > 0:
                missed.add(j)

        ready = [
            j for j, job in enumerate(jobs)
            if j not in complete
            and j not in missed
            and job["release"] <= t < job["deadline"]
            and remaining[j] > 0
        ]
        if not ready:
            continue
        chosen = min(ready, key=lambda j: priority(jobs[j], remaining[j], t))
        remaining[chosen] -= 1
        if remaining[chosen] == 0:
            complete.add(chosen)

    for j, job in enumerate(jobs):
        if j not in complete and j not in missed and remaining[j] > 0:
            missed.add(j)
    return len(missed)


def baseline_edf(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    missed = _simulate(scenario, lambda job, rem, t: (job["deadline"], job["release"], job["task"]))
    return {"algorithm": "EDF", "objective": missed, "wall_time_s": time.perf_counter() - t0}


def baseline_rm(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    missed = _simulate(scenario, lambda job, rem, t: (job["period"], job["deadline"], job["task"]))
    return {"algorithm": "RM", "objective": missed, "wall_time_s": time.perf_counter() - t0}


def baseline_dm(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    missed = _simulate(scenario, lambda job, rem, t: (job["rel_deadline"], job["period"], job["task"]))
    return {"algorithm": "DM", "objective": missed, "wall_time_s": time.perf_counter() - t0}


def baseline_llf(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    missed = _simulate(scenario, lambda job, rem, t: (job["deadline"] - t - rem, job["deadline"], job["task"]))
    return {"algorithm": "LLF", "objective": missed, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "EDF": baseline_edf,
    "RM": baseline_rm,
    "DM": baseline_dm,
    "LLF": baseline_llf,
}
