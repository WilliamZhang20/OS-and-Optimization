"""Exp 4 — Page replacement.

Optimum: Belady's MIN/OPT (closed-form O(T*k)). Also a CP-SAT ILP cross-check for small T.
Baselines: FIFO, LRU, Clock.
"""
from __future__ import annotations

import time
from collections import deque
from typing import Any

from ortools.sat.python import cp_model


# ----------------------------------------------------------------------
# Optimum — Belady's MIN
# ----------------------------------------------------------------------

def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    refs = scenario["refs"]
    k = scenario["k"]
    t0 = time.perf_counter()
    cache: list[int] = []
    faults = 0
    for t, p in enumerate(refs):
        if p in cache:
            continue
        faults += 1
        if len(cache) < k:
            cache.append(p)
            continue
        # Evict page with farthest next use
        future = refs[t + 1:]
        evict_idx = 0
        farthest = -1
        for i, c in enumerate(cache):
            try:
                nxt = future.index(c)
            except ValueError:
                evict_idx = i
                farthest = float("inf")
                break
            if nxt > farthest:
                farthest = nxt
                evict_idx = i
        cache[evict_idx] = p
    return {
        "algorithm": "OPT",
        "objective": faults,
        "wall_time_s": time.perf_counter() - t0,
    }


def solve_ilp_check(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    """ILP version of cache-miss minimization. Only meaningful for small T (e.g. <= 200)."""
    refs = scenario["refs"]
    k = scenario["k"]
    m = scenario["m"]
    T = len(refs)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{p}_{t}") for t in range(T + 1)] for p in range(m)]
    f = [model.NewBoolVar(f"f_{t}") for t in range(T)]

    # Initial cache empty
    for p in range(m):
        model.Add(x[p][0] == 0)
    # Cache size
    for t in range(T + 1):
        model.Add(sum(x[p][t] for p in range(m)) <= k)
    # Requested page in cache after access; fault iff not present before
    for t in range(T):
        rt = refs[t]
        model.Add(x[rt][t + 1] == 1)
        model.Add(f[t] == 1 - x[rt][t])
        # No spurious loads: a page only enters if it was requested
        for p in range(m):
            if p == rt:
                continue
            model.Add(x[p][t + 1] <= x[p][t])
    model.Minimize(sum(f))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"algorithm": "ILP", "objective": None, "status": solver.StatusName(status), "wall_time_s": wall}
    return {"algorithm": "ILP", "objective": int(solver.ObjectiveValue()),
            "status": solver.StatusName(status), "wall_time_s": wall}


# ----------------------------------------------------------------------
# Baselines
# ----------------------------------------------------------------------

def baseline_fifo(scenario):
    refs = scenario["refs"]
    k = scenario["k"]
    t0 = time.perf_counter()
    cache: deque[int] = deque()
    in_cache: set[int] = set()
    faults = 0
    for p in refs:
        if p in in_cache:
            continue
        faults += 1
        if len(cache) >= k:
            old = cache.popleft()
            in_cache.discard(old)
        cache.append(p)
        in_cache.add(p)
    return {"algorithm": "FIFO", "objective": faults, "wall_time_s": time.perf_counter() - t0}


def baseline_lru(scenario):
    refs = scenario["refs"]
    k = scenario["k"]
    t0 = time.perf_counter()
    cache: list[int] = []
    faults = 0
    for p in refs:
        if p in cache:
            cache.remove(p)
            cache.append(p)
            continue
        faults += 1
        if len(cache) >= k:
            cache.pop(0)
        cache.append(p)
    return {"algorithm": "LRU", "objective": faults, "wall_time_s": time.perf_counter() - t0}


def baseline_clock(scenario):
    """Second-chance / Clock algorithm with reference bits."""
    refs = scenario["refs"]
    k = scenario["k"]
    t0 = time.perf_counter()
    frames: list[int | None] = [None] * k
    ref_bit = [0] * k
    pos = 0
    in_cache: dict[int, int] = {}  # page -> slot index
    faults = 0
    for p in refs:
        if p in in_cache:
            ref_bit[in_cache[p]] = 1
            continue
        faults += 1
        # Find victim
        while True:
            if frames[pos] is None:
                victim_slot = pos
                pos = (pos + 1) % k
                break
            if ref_bit[pos] == 0:
                victim_slot = pos
                pos = (pos + 1) % k
                break
            ref_bit[pos] = 0
            pos = (pos + 1) % k
        old = frames[victim_slot]
        if old is not None:
            del in_cache[old]
        frames[victim_slot] = p
        in_cache[p] = victim_slot
        ref_bit[victim_slot] = 1
    return {"algorithm": "Clock", "objective": faults, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "FIFO": baseline_fifo,
    "LRU": baseline_lru,
    "Clock": baseline_clock,
}
