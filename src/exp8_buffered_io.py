"""Exp 8 — Buffered write-back I/O.

Optimum: offline dirty-buffer eviction that minimizes physical disk writes.
Baselines: write-through, FIFO write-back, LRU write-back.
"""
from __future__ import annotations

import time
from collections import deque
from typing import Any


def solve_optimum(scenario: dict, time_limit_s: float = 30.0) -> dict[str, Any]:
    """Belady-style farthest-next-write eviction for a dirty write-back buffer."""
    writes = scenario["writes"]
    k = scenario["k"]
    t0 = time.perf_counter()
    buffer: set[int] = set()
    physical = 0
    for t, block in enumerate(writes):
        if block in buffer:
            continue
        if len(buffer) >= k:
            future = writes[t + 1:]
            victim = None
            farthest = -1
            for cached in buffer:
                try:
                    nxt = future.index(cached)
                except ValueError:
                    victim = cached
                    break
                if nxt > farthest:
                    farthest = nxt
                    victim = cached
            buffer.remove(victim)
            physical += 1
        buffer.add(block)
    physical += len(buffer)
    return {"algorithm": "OPT", "objective": physical, "wall_time_s": time.perf_counter() - t0}


def baseline_write_through(scenario: dict) -> dict[str, Any]:
    t0 = time.perf_counter()
    return {"algorithm": "WriteThrough", "objective": len(scenario["writes"]),
            "wall_time_s": time.perf_counter() - t0}


def baseline_fifo(scenario: dict) -> dict[str, Any]:
    writes = scenario["writes"]
    k = scenario["k"]
    t0 = time.perf_counter()
    q: deque[int] = deque()
    in_buffer: set[int] = set()
    physical = 0
    for block in writes:
        if block in in_buffer:
            continue
        if len(q) >= k:
            old = q.popleft()
            in_buffer.remove(old)
            physical += 1
        q.append(block)
        in_buffer.add(block)
    physical += len(q)
    return {"algorithm": "FIFO-WB", "objective": physical, "wall_time_s": time.perf_counter() - t0}


def baseline_lru(scenario: dict) -> dict[str, Any]:
    writes = scenario["writes"]
    k = scenario["k"]
    t0 = time.perf_counter()
    recency: list[int] = []
    physical = 0
    for block in writes:
        if block in recency:
            recency.remove(block)
            recency.append(block)
            continue
        if len(recency) >= k:
            recency.pop(0)
            physical += 1
        recency.append(block)
    physical += len(recency)
    return {"algorithm": "LRU-WB", "objective": physical, "wall_time_s": time.perf_counter() - t0}


def baseline_periodic_flush(scenario: dict) -> dict[str, Any]:
    """Flush all dirty blocks every k distinct arrivals; simple driver-style batching."""
    writes = scenario["writes"]
    k = scenario["k"]
    t0 = time.perf_counter()
    buffer: set[int] = set()
    physical = 0
    arrivals = 0
    for block in writes:
        if block not in buffer:
            arrivals += 1
        buffer.add(block)
        if arrivals >= k:
            physical += len(buffer)
            buffer.clear()
            arrivals = 0
    physical += len(buffer)
    return {"algorithm": "Periodic", "objective": physical, "wall_time_s": time.perf_counter() - t0}


ALGORITHMS = {
    "OPT": solve_optimum,
    "WriteThrough": baseline_write_through,
    "FIFO-WB": baseline_fifo,
    "LRU-WB": baseline_lru,
    "Periodic": baseline_periodic_flush,
}
