"""Workload generators for all five experiments. Seeded for reproducibility."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Literal

import numpy as np

# ----------------------------------------------------------------------
# Exp 1: CPU scheduling — jobs = list of (release, processing, weight)
# ----------------------------------------------------------------------

def gen_cpu(n: int, regime: Literal["light", "heavy", "bursty"], seed: int) -> dict:
    rng = np.random.default_rng(seed)
    if regime == "light":
        lam = 0.5
        inter = rng.exponential(1 / lam, size=n)
        proc = rng.exponential(5.0, size=n)
    elif regime == "heavy":
        lam = 2.0
        inter = rng.exponential(1 / lam, size=n)
        proc = rng.exponential(5.0, size=n)
    elif regime == "bursty":
        inter = rng.pareto(1.5, size=n) + 0.1
        proc = rng.pareto(1.5, size=n) * 3 + 1
    else:
        raise ValueError(regime)
    releases = np.cumsum(inter).round().astype(int)
    procs = np.maximum(1, proc.round().astype(int))
    weights = rng.integers(1, 11, size=n).tolist()
    jobs = [{"r": int(releases[i]), "p": int(procs[i]), "w": int(weights[i])} for i in range(n)]
    return {"experiment": 1, "n": n, "regime": regime, "seed": seed, "jobs": jobs}


# ----------------------------------------------------------------------
# Exp 2: bin packing — items = list of sizes, capacity B
# ----------------------------------------------------------------------

def gen_bin(n: int, regime: Literal["uniform", "bimodal", "pareto"], seed: int, B: int = 100) -> dict:
    rng = np.random.default_rng(seed)
    if regime == "uniform":
        items = rng.integers(10, 61, size=n).tolist()
    elif regime == "bimodal":
        items = []
        for _ in range(n):
            if rng.random() < 0.5:
                items.append(int(rng.integers(5, 16)))
            else:
                items.append(int(rng.integers(45, 56)))
    elif regime == "pareto":
        raw = rng.pareto(1.5, size=n) * 10 + 5
        items = np.clip(raw, 5, 80).round().astype(int).tolist()
    else:
        raise ValueError(regime)
    return {"experiment": 2, "n": n, "regime": regime, "seed": seed, "B": B, "items": items}


# ----------------------------------------------------------------------
# Exp 3: disk head scheduling — current head + request positions
# ----------------------------------------------------------------------

def gen_disk(n: int, regime: Literal["uniform", "clustered", "localized"], seed: int, M: int = 200) -> dict:
    rng = np.random.default_rng(seed)
    h0 = int(rng.integers(0, M))
    if regime == "uniform":
        # sample without replacement
        requests = rng.choice(M, size=n, replace=False).tolist()
    elif regime == "clustered":
        # Std scales with n so the support has room for n unique integers.
        centers = rng.integers(0, M, size=3)
        sigma = max(10, n / 6)
        reqs: set[int] = set()
        max_attempts = 200 * n
        attempts = 0
        while len(reqs) < n and attempts < max_attempts:
            c = int(centers[rng.integers(0, 3)])
            v = int(np.clip(rng.normal(c, sigma), 0, M - 1))
            reqs.add(v)
            attempts += 1
        if len(reqs) < n:
            pool = [x for x in range(M) if x not in reqs]
            need = n - len(reqs)
            if need > 0 and pool:
                extra = rng.choice(pool, size=min(need, len(pool)), replace=False)
                reqs.update(int(x) for x in extra)
        requests = list(reqs)
    elif regime == "localized":
        sigma = max(30, n / 4)
        reqs = set()
        max_attempts = 200 * n
        attempts = 0
        while len(reqs) < n and attempts < max_attempts:
            v = int(np.clip(rng.normal(h0, sigma), 0, M - 1))
            reqs.add(v)
            attempts += 1
        if len(reqs) < n:
            pool = [x for x in range(M) if x not in reqs]
            need = n - len(reqs)
            if need > 0 and pool:
                extra = rng.choice(pool, size=min(need, len(pool)), replace=False)
                reqs.update(int(x) for x in extra)
        requests = list(reqs)
    else:
        raise ValueError(regime)
    rng.shuffle(requests)
    return {"experiment": 3, "n": n, "regime": regime, "seed": seed, "M": M, "h0": h0, "requests": requests}


# ----------------------------------------------------------------------
# Exp 4: page replacement — reference string, cache size, universe size
# ----------------------------------------------------------------------

def gen_paging(T: int, k: int, regime: Literal["uniform", "looping", "zipfian"], seed: int, m: int = 20) -> dict:
    rng = np.random.default_rng(seed)
    if regime == "uniform":
        refs = rng.integers(0, m, size=T).tolist()
    elif regime == "looping":
        cycle_len = max(2, m // 2)
        cycle = rng.permutation(m)[:cycle_len].tolist()
        refs = [int(cycle[t % cycle_len]) for t in range(T)]
    elif regime == "zipfian":
        # Zipf with shape 1.2 over m pages
        ranks = np.arange(1, m + 1)
        probs = 1.0 / ranks ** 1.2
        probs /= probs.sum()
        perm = rng.permutation(m)  # randomize which page is the popular one
        refs = perm[rng.choice(m, size=T, p=probs)].tolist()
    else:
        raise ValueError(regime)
    refs = [int(x) for x in refs]
    return {"experiment": 4, "T": T, "k": k, "m": m, "regime": regime, "seed": seed, "refs": refs}


# ----------------------------------------------------------------------
# Exp 5: proportional-share — weights, caps, total capacity C
# ----------------------------------------------------------------------

def gen_propshare(n: int, regime: Literal["loose_caps", "tight_caps", "mixed_caps"], seed: int, C: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    weights = np.clip(rng.pareto(1.5, size=n) + 1, 1, 10).tolist()
    if regime == "loose_caps":
        caps = rng.uniform(0.5, 1.0, size=n).tolist()
    elif regime == "tight_caps":
        caps = rng.uniform(0.05, 0.3, size=n).tolist()
    elif regime == "mixed_caps":
        caps = []
        for _ in range(n):
            if rng.random() < 0.5:
                caps.append(float(rng.uniform(0.05, 0.2)))
            else:
                caps.append(float(rng.uniform(0.5, 1.0)))
    else:
        raise ValueError(regime)
    # Ensure feasibility: sum(caps) >= C (otherwise no allocation can fill capacity, but the
    # convex problem is still well-defined — sum(x) <= C with x <= caps is always feasible).
    return {"experiment": 5, "n": n, "regime": regime, "seed": seed, "C": float(C),
            "weights": [float(w) for w in weights], "caps": [float(c) for c in caps]}


# ----------------------------------------------------------------------
# Exp 6: multicore scheduling — periodic tasks on m identical cores
# ----------------------------------------------------------------------

def gen_multicore(
    n: int,
    regime: Literal["balanced", "bursty", "tight"],
    seed: int,
    m: int | None = None,
    horizon: int = 24,
) -> dict:
    rng = np.random.default_rng(seed)
    if m is None:
        m = max(2, (n + 3) // 4)
    periods = rng.choice([4, 6, 8, 12], size=n, replace=True).tolist()
    tasks = []
    total_util = 0.0
    for i, period in enumerate(periods):
        if regime == "balanced":
            util = float(rng.uniform(0.15, 0.45))
        elif regime == "bursty":
            util = float(rng.choice([0.15, 0.25, 0.5, 0.65]))
        elif regime == "tight":
            util = float(rng.uniform(0.35, 0.7))
        else:
            raise ValueError(regime)
        exec_time = max(1, min(period - 1, int(round(util * period))))
        tasks.append({"id": i, "period": int(period), "exec": int(exec_time)})
        total_util += exec_time / period

    # Scale down only when needed so every instance has utilization <= m.
    if total_util > 0.9 * m:
        scale = 0.9 * m / total_util
        for task in tasks:
            task["exec"] = max(1, min(task["period"] - 1, int(np.floor(task["exec"] * scale))))

    return {"experiment": 6, "n": n, "m": m, "horizon": horizon,
            "regime": regime, "seed": seed, "tasks": tasks}


# ----------------------------------------------------------------------
# Exp 7: filesystem block layout — assign logical blocks to disk positions
# ----------------------------------------------------------------------

def gen_filesystem(
    n_blocks: int,
    regime: Literal["sequential", "mixed", "hotspot"],
    seed: int,
) -> dict:
    rng = np.random.default_rng(seed)
    n_files = max(2, n_blocks // 3)
    lengths = [1] * n_files
    for _ in range(n_blocks - n_files):
        lengths[int(rng.integers(0, n_files))] += 1

    files = []
    block = 0
    for file_id, length in enumerate(lengths):
        blocks = list(range(block, block + length))
        files.append({"id": file_id, "blocks": blocks})
        block += length

    trace = []
    if regime == "sequential":
        for _ in range(12):
            f = files[int(rng.integers(0, n_files))]
            trace.extend(f["blocks"])
    elif regime == "mixed":
        for _ in range(18):
            if rng.random() < 0.7:
                f = files[int(rng.integers(0, n_files))]
                trace.extend(f["blocks"])
            else:
                trace.append(int(rng.integers(0, n_blocks)))
    elif regime == "hotspot":
        hot = files[int(rng.integers(0, n_files))]
        for _ in range(20):
            if rng.random() < 0.75:
                trace.extend(hot["blocks"])
            else:
                trace.append(int(rng.integers(0, n_blocks)))
    else:
        raise ValueError(regime)

    return {"experiment": 7, "n": n_blocks, "n_blocks": n_blocks, "regime": regime,
            "seed": seed, "h0": int(rng.integers(0, n_blocks)), "files": files, "trace": trace}


# ----------------------------------------------------------------------
# Exp 8: buffered write-back I/O — dirty-block cache with coalescing
# ----------------------------------------------------------------------

def gen_buffered_io(
    T: int,
    k: int,
    regime: Literal["uniform", "looping", "hotset"],
    seed: int,
    m: int = 20,
) -> dict:
    rng = np.random.default_rng(seed)
    if regime == "uniform":
        writes = rng.integers(0, m, size=T).tolist()
    elif regime == "looping":
        cycle = rng.permutation(m)[:max(k + 2, m // 2)].tolist()
        writes = [int(cycle[t % len(cycle)]) for t in range(T)]
    elif regime == "hotset":
        hot = rng.permutation(m)[:max(2, k)].tolist()
        writes = []
        for _ in range(T):
            if rng.random() < 0.8:
                writes.append(int(hot[int(rng.integers(0, len(hot)))]))
            else:
                writes.append(int(rng.integers(0, m)))
    else:
        raise ValueError(regime)
    return {"experiment": 8, "T": T, "n": T, "k": k, "m": m,
            "regime": regime, "seed": seed, "writes": [int(x) for x in writes]}


# ----------------------------------------------------------------------
# Exp 9: real-time preemptive scheduling — periodic jobs with deadlines
# ----------------------------------------------------------------------

def gen_realtime(
    n: int,
    regime: Literal["implicit", "constrained", "overloaded"],
    seed: int,
    horizon: int = 48,
) -> dict:
    rng = np.random.default_rng(seed)
    periods = rng.choice([4, 6, 8, 12, 16], size=n, replace=True).tolist()
    tasks = []
    for i, period in enumerate(periods):
        if regime == "implicit":
            util = float(rng.uniform(0.08, 0.25))
            deadline = int(period)
        elif regime == "constrained":
            util = float(rng.uniform(0.12, 0.35))
            deadline = int(max(2, rng.integers(max(2, period // 2), period + 1)))
        elif regime == "overloaded":
            util = float(rng.uniform(0.22, 0.5))
            deadline = int(max(2, rng.integers(max(2, period // 2), period + 1)))
        else:
            raise ValueError(regime)
        exec_time = max(1, min(deadline, int(round(util * period))))
        tasks.append({"id": i, "period": int(period), "exec": int(exec_time), "deadline": deadline})
    return {"experiment": 9, "n": n, "horizon": horizon,
            "regime": regime, "seed": seed, "tasks": tasks}


# ----------------------------------------------------------------------
# Driver: generate all scenarios and write to scenarios/exp{i}/*.json
# ----------------------------------------------------------------------

def generate_all(out_dir: str, n_seeds: int = 5) -> dict:
    """Generate the full sweep. Returns a manifest dict."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    manifest: dict = {"n_seeds": n_seeds, "scenarios": {i: [] for i in range(1, 10)}}

    def _write(exp: int, name: str, payload: dict) -> str:
        d = out / f"exp{exp}"
        d.mkdir(exist_ok=True)
        p = d / f"{name}.json"
        with p.open("w") as f:
            json.dump(payload, f)
        manifest["scenarios"][exp].append(str(p))
        return str(p)

    # Exp 1
    for n in [10, 50, 200]:
        for regime in ["light", "heavy", "bursty"]:
            for seed in range(n_seeds):
                payload = gen_cpu(n, regime, seed)
                _write(1, f"n{n}_{regime}_s{seed}", payload)

    # Exp 2
    for n in [20, 100, 500]:
        for regime in ["uniform", "bimodal", "pareto"]:
            for seed in range(n_seeds):
                payload = gen_bin(n, regime, seed)
                _write(2, f"n{n}_{regime}_s{seed}", payload)

    # Exp 3
    for n in [10, 50, 200]:
        for regime in ["uniform", "clustered", "localized"]:
            for seed in range(n_seeds):
                payload = gen_disk(n, regime, seed)
                _write(3, f"n{n}_{regime}_s{seed}", payload)

    # Exp 4
    for T in [50, 200, 1000]:
        for k in [3, 5, 10]:
            for regime in ["uniform", "looping", "zipfian"]:
                for seed in range(n_seeds):
                    payload = gen_paging(T, k, regime, seed)
                    _write(4, f"T{T}_k{k}_{regime}_s{seed}", payload)

    # Exp 5
    for n in [5, 20, 100]:
        for regime in ["loose_caps", "tight_caps", "mixed_caps"]:
            for seed in range(n_seeds):
                payload = gen_propshare(n, regime, seed)
                _write(5, f"n{n}_{regime}_s{seed}", payload)

    # Exp 6
    for n in [4, 8, 12]:
        for regime in ["balanced", "bursty", "tight"]:
            for seed in range(n_seeds):
                payload = gen_multicore(n, regime, seed)
                _write(6, f"n{n}_{regime}_s{seed}", payload)

    # Exp 7
    for n_blocks in [6, 8, 10]:
        for regime in ["sequential", "mixed", "hotspot"]:
            for seed in range(n_seeds):
                payload = gen_filesystem(n_blocks, regime, seed)
                _write(7, f"b{n_blocks}_{regime}_s{seed}", payload)

    # Exp 8
    for T in [40, 120, 400]:
        for k in [3, 5]:
            for regime in ["uniform", "looping", "hotset"]:
                for seed in range(n_seeds):
                    payload = gen_buffered_io(T, k, regime, seed)
                    _write(8, f"T{T}_k{k}_{regime}_s{seed}", payload)

    # Exp 9
    for n in [4, 8, 12]:
        for regime in ["implicit", "constrained", "overloaded"]:
            for seed in range(n_seeds):
                payload = gen_realtime(n, regime, seed)
                _write(9, f"n{n}_{regime}_s{seed}", payload)

    with (out / "manifest.json").open("w") as f:
        json.dump(manifest, f, indent=2)

    return manifest


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="scenarios")
    ap.add_argument("--seeds", type=int, default=5)
    args = ap.parse_args()
    m = generate_all(args.out, n_seeds=args.seeds)
    counts = {k: len(v) for k, v in m["scenarios"].items()}
    print(f"Generated scenarios per experiment: {counts}")
    print(f"Total: {sum(counts.values())}")
