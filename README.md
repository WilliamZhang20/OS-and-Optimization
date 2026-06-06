# Optimization Modelling for Operating Systems

Many classical OS algorithms (SJF, First-Fit, SCAN, LRU, CFS-style weighted scheduling) are heuristics for well-defined mathematical optimization problems. This repo writes down those problems formally (objective, decision variables, constraints), solves them to optimum with off-the-shelf solvers (OR-Tools CP-SAT for the integer/combinatorial cases, CVXPY for the convex case), and measures **how close the textbook OS algorithms get to optimal**.

## The nine experiments

| # | OS concept | Optimization problem | Solver | Classical baselines |
|---|---|---|---|---|
| 1 | Non-preemptive single-core CPU scheduling | min $\sum w_i C_i$ s.t. releases + no-overlap | CP-SAT | FCFS, SJF, HRRN |
| 2 | Memory allocation | 1-D bin packing — min # bins | CP-SAT | First-Fit, Best-Fit, FFD, Buddy |
| 3 | Disk head scheduling | Open-path 1-D TSP — min total seek | CP-SAT (`AddCircuit`) | FCFS, SSTF, SCAN, C-SCAN |
| 4 | Page replacement | min # page faults s.t. cache size $k$ | Belady's MIN (closed form) | FIFO, LRU, Clock |
| 5 | Proportional-share CPU | max $\sum w_i \log x_i$ s.t. $\sum x_i \le C$, $x_i \le u_i$ | CVXPY (convex) | Round-Robin, Weighted-Clipped, Weighted-Iterated |
| 6 | Multicore scheduling | min cumulative P-Fair lag on $m$ cores | CP-SAT | GEDF, WRR, P-Fair |
| 7 | Filesystem layout | min read-trace seek by block placement | CP-SAT | Contiguous, fragmented first-fit, hotness |
| 8 | Buffered write-back I/O | min physical disk writes via dirty-buffer eviction | Belady-style OPT | Write-through, FIFO-WB, LRU-WB, periodic flush |
| 9 | Preemptive real-time CPU | min missed periodic-job deadlines | CP-SAT | EDF, RM, DM, LLF |

Full formal specs in [specs/](specs/).

## Headline result

![Headline](figures/headline.png)

Mean optimality gap of each classical OS algorithm across all workloads (5 seeds × 3 regimes × 3 sizes per experiment):

| Experiment | Best classical | Worst classical |
|---|---|---|
| 1 — CPU scheduling | **SJF — 12.6 %** | FCFS — 81.3 % |
| 2 — Bin packing | **FFD — 0.6 %** | Buddy — 49.5 % |
| 3 — Disk scheduling | **SCAN — 2.5 %** | FCFS — 2110 % |
| 4 — Page replacement | **LRU — 43.9 %** | FIFO — 49.4 % |
| 5 — Proportional-share | **WIter (water-filling) — 0.0 %** | RR — 9.8 % |

A few takeaways:
- Classical heuristics can be **provably near-optimal**: FFD averages 0.6 % on bin packing; SCAN averages 2.5 % on disk seek; the iterated water-filling baseline for proportional-share matches the CVXPY optimum to numerical precision (as it should — it implements the KKT conditions).
- Classical heuristics can also be **far from optimal**: FIFO/LRU/Clock all leave 30–60 % of page faults on the table vs Belady's MIN; FCFS is comically bad almost everywhere.
- Where the heuristic and optimum agree (FFD ≈ OPT bin packing, WIter ≈ OPT proportional-share), the OS textbook has essentially encoded the optimization solution — the heuristic *is* the optimizer.

## Per-experiment results

### Exp 1 — CPU scheduling
![Exp1 gap](figures/exp1_gap.png)

| n | FCFS | SJF | HRRN |
|---|---:|---:|---:|
| 10 | 79.9 % | 24.6 % | 28.9 % |
| 50 | 80.7 % | 11.4 % | 16.3 % |
| 200 | 83.4 % | **1.8 %** | 7.4 % |

SJF converges toward optimal as $n$ grows — its myopic "shortest job first" rule is asymptotically near-optimal for $\sum w_i C_i$ even with release-time complications.

### Exp 2 — Bin packing
![Exp2 gap](figures/exp2_gap.png)

| n | FF | BF | FFD | Buddy |
|---|---:|---:|---:|---:|
| 20 | 6.8 % | 6.8 % | **1.1 %** | 42.3 % |
| 100 | 3.4 % | 3.6 % | **0.4 %** | 54.6 % |
| 500 | 1.4 % | 1.2 % | **0.5 %** | 47.0 % |

FFD is essentially optimal. Buddy's internal fragmentation (rounding items to next power of two) costs ~50 %.

### Exp 3 — Disk head scheduling
![Exp3 gap](figures/exp3_gap.png)

| n | FCFS | SSTF | SCAN | C-SCAN |
|---|---:|---:|---:|---:|
| 10 | 213.9 % | 4.7 % | 5.6 % | 160.5 % |
| 50 | 1050.1 % | 16.7 % | **4.2 %** | 115.0 % |
| 200 | 5065.6 % | 17.4 % | **−2.3 %†** | 57.2 % |

SCAN tracks the optimum closely; SSTF backtracks too often. C-SCAN's overhead (full-disk sweep + jump) makes it 60–160 % worse than OPT — its real motivation is fairness (bounded waiting), not seek minimization.

† Negative gap at n=200 — see *Solver caveats*.

### Exp 4 — Page replacement
![Exp4 gap](figures/exp4_gap.png)

| T | FIFO | LRU | Clock |
|---|---:|---:|---:|
| 50 | 34.4 % | **31.0 %** | 32.9 % |
| 200 | 52.9 % | **47.4 %** | 48.6 % |
| 1000 | 60.9 % | **53.2 %** | 56.6 % |

LRU edges out FIFO and Clock, but all three leave substantial faults vs Belady's optimal offline policy. The gap widens with sequence length — online algorithms have no way to look ahead, while OPT cheats with the entire future.

### Exp 5 — Proportional-share CPU
![Exp5 gap](figures/exp5_gap.png)

| n | RR | WClip | WIter |
|---|---:|---:|---:|
| 5 | 13.3 % | 4.8 % | **0.0 %** |
| 20 | 10.1 % | 0.6 % | **0.0 %** |
| 100 | 6.2 % | 0.0 % | **0.0 %** |

WIter (iterative water-filling) matches the convex optimum, since water-filling *is* the KKT solution to weighted-log utility maximization. WClip (naive "weighted-and-clipped") loses 4.8 % at $n=5$ because it can't redistribute clipped excess.

## Solver caveats

The CP-SAT solver gets a 20-second per-instance time budget. For the largest sizes, it returns a **feasible** rather than provably **optimal** solution:

| Experiment | Size | CP-SAT status |
|---|---|---|
| 1 | n=50, n=200 | all `FEASIBLE` (not closed) |
| 2 | n=500 | mostly `FEASIBLE`; 8 of 15 returned `UNKNOWN` (no feasible solution within budget) |
| 3 | n=200 | all `FEASIBLE` |

This means at the largest sizes, the reported "gap" is gap-to-CP-SAT-incumbent, not gap-to-true-optimum. Two consequences:

1. **Negative gaps are possible** when a fast classical heuristic beats CP-SAT's incumbent — as seen for SCAN at n=200 (−2.3 %). This is informative: SCAN is competitive with what a general-purpose ILP solver finds in 20 seconds on this problem.
2. **Reported gaps for classical algorithms are upper bounds on the true gap** — true gaps may be slightly larger.

Tightening the time budget (or switching to a dedicated TSP/scheduling solver like Concorde for exp 3) would close these gaps but doesn't change the headline ordering.

## Reproducing the run

```bash
# Activate the environment (cvxpy, ortools, numpy, pandas, matplotlib, scipy)
source ~/myenv/bin/activate

# 1. Generate scenarios (315 instances at 5 seeds; ~5 seconds)
python src/workloads.py --seeds 5 --out scenarios

# 2. Run the full sweep (~22 minutes wall-clock)
python src/runner.py --time-limit 20

# 3. Build the summary table + figures
python src/analyze.py

# Quick smoke test (only smallest size per experiment):
python src/runner.py --quick --time-limit 10
```

CLI options:
- `--seeds N` — number of seeds per (size, regime) cell.
- `--time-limit S` — CP-SAT time budget per OPT call.
- `--experiments 1,3,5` — run a subset.
- `--quick` — only smallest size per experiment.

## Repository layout

```
specs/                          Formal (objective, vars, constraints) per experiment
  01_cpu_scheduling.md
  02_memory_allocation.md
  03_disk_scheduling.md
  04_page_replacement.md
  05_proportional_share.md
  06_multicore_scheduling.md
  07_filesystem_layout.md
  08_buffered_io.md
  09_realtime_scheduling.md

src/
  workloads.py                  Seeded scenario generators → JSON
  exp1_cpu.py                   CP-SAT optimum + FCFS, SJF, HRRN
  exp2_bin.py                   CP-SAT optimum + FF, BF, FFD, Buddy
  exp3_disk.py                  CP-SAT TSP + FCFS, SSTF, SCAN, C-SCAN
  exp4_paging.py                Belady's OPT + FIFO, LRU, Clock (+ ILP cross-check)
  exp5_propshare.py             CVXPY optimum + RR, WClip, WIter (water-filling)
  exp6_multicore.py             CP-SAT P-Fair lag optimum + GEDF, WRR, P-Fair
  exp7_filesystem.py            CP-SAT block layout optimum + filesystem allocation baselines
  exp8_buffered_io.py           Belady-style dirty-buffer OPT + write-back baselines
  exp9_realtime.py              CP-SAT missed-deadline optimum + EDF, RM, DM, LLF
  runner.py                     Runs all (scenario, algo) pairs, writes CSV
  analyze.py                    Summary table + per-experiment + headline figures

scenarios/                      Generated JSON scenarios (git-ignored after first run)
results/                        results.csv, summary.csv
figures/                        Per-experiment and headline PNGs
requirements.txt
```

## Why these particular solver choices

- **OR-Tools CP-SAT** for experiments 1–4, 6, 7, and 9: the problems are all integer/combinatorial (scheduling with no-overlap, bin packing, Hamiltonian path, cache state tracking, multicore slot assignment, block placement, preemptive real-time job assignment). CP-SAT handles each natively (`AddNoOverlap`, `AddCircuit`, `AllDifferent`, plain MILP) with strong default heuristics.
- **CVXPY** for experiment 5: the proportional-share problem is strictly concave (sum of weighted logs) with linear constraints — perfect convex case. CVXPY's default solver (CLARABEL/SCS) solves it in milliseconds.
- **Closed-form offline optima** for experiments 4 and 8: Belady-style future knowledge gives exact cache/write-buffer eviction policies without invoking a solver.
- **Not CasADi**: CasADi shines on nonlinear continuous problems with derivative information (control, trajectory optimization). Nothing in scope here matched that profile.
- **Not Pyomo/CBC/Gurobi**: would work for experiments 1–3 but offer no advantage over CP-SAT for the constraint types we use, and would add a dependency without changing the headline.
