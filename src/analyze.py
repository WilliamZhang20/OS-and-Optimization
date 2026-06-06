"""Produce summary table + figures from results/results.csv.

Outputs:
- results/summary_by_exp_size_algo.csv  — mean/std of gap and wall-time per cell
- figures/exp{i}_gap.png                — gap vs problem size, one line per algo
- figures/exp{i}_time.png               — wall-time vs problem size
- figures/headline.png                  — single combined chart for the README
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

EXP_TITLES = {
    1: "CPU scheduling (min Σwᵢ·Cᵢ)",
    2: "Bin packing (min # bins)",
    3: "Disk scheduling (min total seek)",
    4: "Page replacement (min faults)",
    5: "Proportional-share CPU (max Σwᵢ log xᵢ)",
    6: "Multicore scheduling (min P-Fair lag)",
    7: "Filesystem layout (min read seek)",
    8: "Buffered write-back I/O (min disk writes)",
    9: "Real-time scheduling (min missed deadlines)",
}

EXP_SIZE_COL = {i: "n" for i in range(1, 10)}  # 'n' is T for trace-length experiments


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    grp = df.groupby(["experiment", "n", "regime", "algorithm"], dropna=False)
    summary = grp.agg(
        gap_mean=("gap_pct", "mean"),
        gap_std=("gap_pct", "std"),
        gap_min=("gap_pct", "min"),
        gap_max=("gap_pct", "max"),
        time_mean=("wall_time_s", "mean"),
        time_max=("wall_time_s", "max"),
        n_runs=("gap_pct", "count"),
    ).reset_index()
    return summary


def plot_per_experiment(df: pd.DataFrame, exp: int, out_dir: Path):
    sub = df[df.experiment == exp].copy()
    if sub.empty:
        return
    algos = sorted(sub.algorithm.unique(), key=lambda a: (a != "OPT", a))
    sizes = sorted(sub["n"].unique())

    # Gap plot (omit OPT since it's always 0; group across regimes)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for algo in algos:
        if algo == "OPT":
            continue
        a = sub[sub.algorithm == algo]
        means = [a[a["n"] == s]["gap_pct"].mean() for s in sizes]
        stds = [a[a["n"] == s]["gap_pct"].std() for s in sizes]
        ax.errorbar(sizes, means, yerr=stds, marker="o", capsize=3, label=algo)
    ax.set_xlabel("Problem size (n)")
    ax.set_ylabel("Optimality gap (%)")
    ax.set_title(f"Exp {exp} — {EXP_TITLES[exp]}\nGap vs classical algorithm (lower is better)")
    ax.axhline(0, color="black", linewidth=0.5, linestyle="--", alpha=0.5)
    ax.legend()
    ax.set_xscale("log")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / f"exp{exp}_gap.png", dpi=120)
    plt.close(fig)

    # Time plot (include OPT)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for algo in algos:
        a = sub[sub.algorithm == algo]
        means = [a[a["n"] == s]["wall_time_s"].mean() for s in sizes]
        ax.plot(sizes, means, marker="o", label=algo)
    ax.set_xlabel("Problem size (n)")
    ax.set_ylabel("Wall-clock time (s)")
    ax.set_title(f"Exp {exp} — {EXP_TITLES[exp]}\nWall-clock time per instance")
    ax.set_yscale("log")
    ax.set_xscale("log")
    ax.legend()
    ax.grid(True, alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(out_dir / f"exp{exp}_time.png", dpi=120)
    plt.close(fig)


def plot_headline(df: pd.DataFrame, out_dir: Path):
    """One compact grid: gap of classical algorithms per exp + OPT time."""
    fig, axes = plt.subplots(4, 3, figsize=(13, 13))

    for idx, exp in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9]):
        r, c = divmod(idx, 3)
        ax = axes[r, c]
        sub = df[df.experiment == exp]
        if sub.empty:
            ax.set_visible(False)
            continue
        algos = [a for a in sub.algorithm.unique() if a != "OPT"]
        means = []
        labels = []
        for a in algos:
            v = sub[sub.algorithm == a]["gap_pct"].mean()
            means.append(v)
            labels.append(a)
        order = np.argsort(means)
        means = [means[i] for i in order]
        labels = [labels[i] for i in order]
        ax.barh(labels, means, color=["#2ca02c" if m < 5 else "#ff7f0e" if m < 30 else "#d62728" for m in means])
        ax.axvline(0, color="black", linewidth=0.5)
        ax.set_xlabel("Mean optimality gap (%)")
        ax.set_title(f"Exp {exp}\n{EXP_TITLES[exp]}", fontsize=9)
        ax.grid(True, axis="x", alpha=0.3)

    # Last cell: time scaling of OPT across experiments
    ax = axes[3, 0]
    for exp in sorted(df.experiment.unique()):
        sub = df[(df.experiment == exp) & (df.algorithm == "OPT")]
        if sub.empty:
            continue
        sizes = sorted(sub["n"].unique())
        times = [sub[sub["n"] == s]["wall_time_s"].mean() for s in sizes]
        ax.plot(sizes, times, marker="o", label=f"Exp {exp}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Problem size (n)")
    ax.set_ylabel("OPT wall-clock (s)")
    ax.set_title("Solver scaling")
    ax.grid(True, alpha=0.3, which="both")
    ax.legend(fontsize=8)

    axes[3, 1].set_visible(False)
    axes[3, 2].set_visible(False)

    fig.suptitle("OS algorithms vs mathematical optimum — headline results", fontsize=12)
    fig.tight_layout()
    fig.savefig(out_dir / "headline.png", dpi=120)
    plt.close(fig)


def print_headline_table(summary: pd.DataFrame):
    """Print one line per (exp, algo): mean gap across all sizes/regimes."""
    grp = summary.groupby(["experiment", "algorithm"])
    avg = grp["gap_mean"].mean().unstack("algorithm")
    print("\n=== HEADLINE — mean optimality gap (%) across all workloads per experiment ===")
    print(avg.to_string(float_format=lambda v: f"{v:7.2f}" if not pd.isna(v) else "      —"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/results.csv")
    ap.add_argument("--summary-out", default="results/summary.csv")
    ap.add_argument("--figures", default="figures")
    args = ap.parse_args()

    df = pd.read_csv(args.results)
    df = df[df.objective.notna()]  # drop failed runs

    out_fig = Path(args.figures)
    out_fig.mkdir(parents=True, exist_ok=True)

    summary = summarize(df)
    summary.to_csv(args.summary_out, index=False)
    print(f"Wrote {args.summary_out} ({len(summary)} rows)")

    for exp in sorted(df.experiment.unique()):
        plot_per_experiment(df, int(exp), out_fig)
    plot_headline(df, out_fig)

    print_headline_table(summary)

    # Failure report
    raw = pd.read_csv(args.results)
    failed = raw[raw.objective.isna()]
    if len(failed):
        print(f"\nWARNING — {len(failed)} runs failed:")
        print(failed[["experiment", "scenario_file", "algorithm", "status", "error"]].to_string(index=False))


if __name__ == "__main__":
    main()
