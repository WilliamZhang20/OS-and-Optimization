# Experiment 1 — CPU Scheduling as Weighted Completion-Time Minimization

## OS concept
Non-preemptive single-core CPU scheduling. The OS picks the order in which a ready queue of jobs runs on one CPU. Classical heuristics: **FCFS**, **SJF** (shortest-job-first), **HRRN** (highest response ratio next).

## Optimization formulation

### Inputs
- Set of jobs $J = \{1, \dots, n\}$.
- Each job $i$ has:
  - Release time $r_i \in \mathbb{Z}_{\ge 0}$ — earliest time it can start.
  - Processing time $p_i \in \mathbb{Z}_{> 0}$ — CPU burst length.
  - Weight $w_i \in \mathbb{Z}_{> 0}$ — priority / importance.

### Decision variables
- $s_i \in \mathbb{Z}_{\ge 0}$ — start time of job $i$.
- (Derived) completion time $C_i = s_i + p_i$.

### Objective
Minimize the weighted sum of completion times:

$$\min \; \sum_{i \in J} w_i \cdot C_i$$

This is the canonical $1 \mid r_j \mid \sum w_j C_j$ scheduling problem (strongly NP-hard).

### Constraints
1. **Release:** $s_i \ge r_i \quad \forall i \in J$.
2. **No overlap (single core):** for all $i \ne j$, either $s_i + p_i \le s_j$ or $s_j + p_j \le s_i$.

In OR-Tools CP-SAT this is encoded as `IntervalVar(s_i, p_i, s_i + p_i)` for each job + a single `AddNoOverlap` constraint over all intervals.

### Why optimum is non-trivial
- Without release times, SJF is optimal for $\sum C_i$ (unweighted). With weights and release times, no greedy rule is optimal.
- WSPT (weighted shortest processing time) is optimal **only** when all $r_i = 0$ — our workloads include nonzero releases.

## Workload generator

Three problem sizes: $n \in \{10, 50, 200\}$. For each $n$, three arrival regimes:

| Regime | Release times | Processing times | Weights |
|---|---|---|---|
| `light` | $r_i \sim$ Poisson process, $\lambda = 0.5$ | $p_i \sim \text{Exp}(\mu = 5)$, rounded | $w_i \sim U\{1, \dots, 10\}$ |
| `heavy` | $r_i \sim$ Poisson, $\lambda = 2.0$ | $p_i \sim \text{Exp}(\mu = 5)$, rounded | $w_i \sim U\{1, \dots, 10\}$ |
| `bursty` | $r_i \sim$ Pareto inter-arrivals (shape=1.5) | $p_i \sim \text{Pareto}(\text{shape}=1.5)$, rounded | $w_i \sim U\{1, \dots, 10\}$ |

All processing/release times rounded to integers $\ge 1$. 30 seeds per $(n, \text{regime})$ cell → 270 instances.

## Baselines (classical OS algorithms)
- **FCFS** — run in order of $r_i$.
- **SJF (non-preemptive)** — at each scheduling decision, among jobs with $r_i \le t$, pick the smallest $p_i$.
- **HRRN** — pick the job with the highest response ratio $(w_{\text{wait}} + p_i) / p_i$ where $w_{\text{wait}} = t - r_i$.

## Solver
OR-Tools **CP-SAT**. Time limit per instance: 60 s. Record the proven optimum (or the best lower/upper bound + gap if not closed within budget).

## Metric
For each (instance, algorithm):

$$\text{gap}_{\text{algo}} = \frac{\text{obj}_{\text{algo}} - \text{obj}^*}{\text{obj}^*} \times 100\%$$

Report per-cell mean ± std of gap and wall-clock time.
