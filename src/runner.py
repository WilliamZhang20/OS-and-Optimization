"""Run every algorithm on every scenario and write a results CSV.

Usage:
    python src/runner.py --scenarios scenarios --out results/results.csv
    python src/runner.py --quick           # only the smallest size of each exp
    python src/runner.py --experiments 1,2 # subset of experiments
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import exp1_cpu
import exp2_bin
import exp3_disk
import exp4_paging
import exp5_propshare
import exp6_multicore
import exp7_filesystem
import exp8_buffered_io
import exp9_realtime

EXP = {
    1: exp1_cpu,
    2: exp2_bin,
    3: exp3_disk,
    4: exp4_paging,
    5: exp5_propshare,
    6: exp6_multicore,
    7: exp7_filesystem,
    8: exp8_buffered_io,
    9: exp9_realtime,
}


# Quick-mode size filters (substring match against scenario filename)
QUICK_FILTERS = {
    1: ["n10_"],
    2: ["n20_"],
    3: ["n10_"],
    4: ["T50_"],
    5: ["n5_"],
    6: ["n4_"],
    7: ["b6_"],
    8: ["T40_"],
    9: ["n4_"],
}


def load_scenario(path: Path) -> dict:
    with path.open() as f:
        return json.load(f)


def list_scenarios(scenarios_dir: Path, experiments: list[int], quick: bool) -> list[tuple[int, Path]]:
    out: list[tuple[int, Path]] = []
    for exp in experiments:
        d = scenarios_dir / f"exp{exp}"
        if not d.exists():
            continue
        files = sorted(d.glob("*.json"))
        if quick:
            files = [f for f in files if any(s in f.name for s in QUICK_FILTERS[exp])]
        out.extend((exp, f) for f in files)
    return out


def run_one(exp: int, scenario_path: Path, time_limit_s: float) -> list[dict]:
    """Run all algorithms for one scenario. Returns one row per algorithm."""
    scenario = load_scenario(scenario_path)
    module = EXP[exp]
    rows: list[dict] = []
    base_row = {
        "experiment": exp,
        "scenario_file": scenario_path.name,
        "n": scenario.get("n") or scenario.get("T"),
        "regime": scenario.get("regime"),
        "seed": scenario.get("seed"),
    }
    # Cache/buffer experiments have T,k — record k too
    if exp in (4, 8):
        base_row["k"] = scenario.get("k")

    # Run OPT first so we have a reference for the gap
    opt_obj = None
    for name, fn in module.ALGORITHMS.items():
        try:
            if name == "OPT":
                r = fn(scenario, time_limit_s=time_limit_s)
            else:
                r = fn(scenario)
        except Exception as e:
            r = {"algorithm": name, "objective": None, "error": f"{type(e).__name__}: {e}",
                 "wall_time_s": 0.0}
        if name == "OPT":
            opt_obj = r.get("objective")
        row = dict(base_row)
        row["algorithm"] = name
        row["objective"] = r.get("objective")
        row["bound"] = r.get("bound")
        row["wall_time_s"] = r.get("wall_time_s")
        row["status"] = r.get("status", "")
        row["error"] = r.get("error", "")
        rows.append(row)

    # Compute optimality gap
    # For maximization (exp 5), gap = (OPT - algo) / |OPT|.
    # For minimization (1-4), gap = (algo - OPT) / OPT.
    for row in rows:
        if opt_obj is None or row["objective"] is None:
            row["gap_pct"] = None
            continue
        if exp == 5:
            denom = abs(opt_obj) if opt_obj != 0 else 1.0
            row["gap_pct"] = 100.0 * (opt_obj - row["objective"]) / denom
        else:
            denom = opt_obj if opt_obj != 0 else 1.0
            row["gap_pct"] = 100.0 * (row["objective"] - opt_obj) / denom
        if row["algorithm"] == "OPT" and row.get("bound") is not None:
            if exp == 5:
                denom = abs(row["objective"]) if row["objective"] != 0 else 1.0
                row["solver_gap_pct"] = 100.0 * (row["bound"] - row["objective"]) / denom
            else:
                denom = row["objective"] if row["objective"] != 0 else 1.0
                row["solver_gap_pct"] = 100.0 * (row["objective"] - row["bound"]) / denom
        else:
            row["solver_gap_pct"] = None
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="scenarios")
    ap.add_argument("--out", default="results/results.csv")
    ap.add_argument("--quick", action="store_true",
                    help="Only run smallest size of each experiment")
    ap.add_argument("--experiments", default="1,2,3,4,5,6,7,8,9")
    ap.add_argument("--time-limit", type=float, default=30.0,
                    help="Time limit per OPT solve in seconds")
    args = ap.parse_args()

    experiments = [int(x) for x in args.experiments.split(",") if x.strip()]
    scenarios = list_scenarios(Path(args.scenarios), experiments, args.quick)
    print(f"Found {len(scenarios)} scenarios across experiments {experiments}"
          + (" (quick mode)" if args.quick else ""))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["experiment", "scenario_file", "n", "k", "regime", "seed",
                  "algorithm", "objective", "bound", "gap_pct", "solver_gap_pct",
                  "wall_time_s", "status", "error"]
    n_done = 0
    t_start = time.perf_counter()
    with out_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for exp, path in scenarios:
            rows = run_one(exp, path, args.time_limit)
            for row in rows:
                writer.writerow(row)
            n_done += 1
            if n_done % 5 == 0 or n_done == len(scenarios):
                elapsed = time.perf_counter() - t_start
                print(f"  {n_done}/{len(scenarios)} scenarios done ({elapsed:.1f}s elapsed)")

    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
