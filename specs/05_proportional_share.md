# Experiment 5 — Proportional-Share CPU Allocation as Weighted Utility Maximization

## OS concept
Allocate fractional CPU shares to $n$ concurrent tasks subject to a total-capacity constraint and per-task usage caps (e.g., an I/O-bound task can't usefully consume more than some maximum). The Linux **CFS** weighted-fair queueing and **proportional-share** schedulers approximate this. Classical heuristics: **Round-Robin** (equal shares) and **weighted** (proportional to weights, ignoring caps).

This is our one **continuous / convex** experiment.

## Optimization formulation

### Inputs
- Tasks $I = \{1, \dots, n\}$ with positive weights $w_i > 0$.
- Total CPU capacity $C > 0$ (normalize to $C = 1$).
- Per-task upper bound $u_i \in (0, 1]$ — maximum fractional CPU task $i$ can use.

### Decision variables
- $x_i \in \mathbb{R}_{\ge 0}$ — fractional CPU share of task $i$.

### Objective
Maximize weighted proportional fairness (Kelly's utility):

$$\max \; \sum_{i \in I} w_i \log(x_i)$$

### Constraints
1. **Capacity:** $\sum_{i \in I} x_i \le C$.
2. **Upper bound:** $x_i \le u_i \quad \forall i$.
3. **Non-negativity:** $x_i \ge 0$. (Plus $x_i \ge \varepsilon$ implicit via $\log$; we set a small lower bound $x_i \ge 10^{-6}$ for solver stability.)

### Why optimum is non-trivial
- **Without** the caps $u_i$, the closed-form optimum is $x_i^* = C \cdot w_i / \sum_j w_j$ — and the "weighted" baseline matches it exactly (gap = 0).
- **With** caps, the optimum requires water-filling: tasks whose proportional allocation exceeds their cap saturate at $u_i$, freeing capacity that the remaining tasks split proportionally. The naive "weighted-and-clipped" heuristic is suboptimal because it doesn't redistribute the freed capacity. This is the standard motivation for solving it as a convex program.

The problem is **strictly concave** in $x$ on the feasible region → unique optimum, fast convergence.

## Workload generator

Three problem sizes: $n \in \{5, 20, 100\}$.

| Regime | Weights $w_i$ | Caps $u_i$ |
|---|---|---|
| `loose_caps` | $w_i \sim \text{Pareto}(1.5)$ clipped to $[1, 10]$ | $u_i \sim U[0.5, 1.0]$ (caps rarely bind) |
| `tight_caps` | $w_i \sim \text{Pareto}(1.5)$ clipped to $[1, 10]$ | $u_i \sim U[0.05, 0.3]$ (caps often bind, weighted heuristic suboptimal) |
| `mixed_caps` | $w_i \sim \text{Pareto}(1.5)$ clipped to $[1, 10]$ | $u_i$: 50% from $U[0.05, 0.2]$, 50% from $U[0.5, 1.0]$ |

30 seeds per $(n, \text{regime})$ → 270 instances. We discard infeasible instances where $\sum u_i < C$.

## Baselines (classical OS algorithms)
- **Round-Robin (RR)** — equal shares $x_i = \min(C/n, u_i)$, ignoring weights. Discard any excess capacity.
- **Weighted-clipped (CFS-style)** — $x_i = \min(C \cdot w_i / \sum w_j, u_i)$. Doesn't redistribute clipped excess.
- **Weighted-iterated** — apply weighted-clipped, then re-distribute leftover capacity proportionally over un-saturated tasks; iterate. This is essentially water-filling, so it should match OPT — included to verify our optimization adds value over the *best* classical heuristic.

## Solver
**CVXPY** with default solver (SCS or CLARABEL). Time limit irrelevant — these problems solve in milliseconds.

## Metric
Optimality gap on the *objective* (utility, not shares):

$$\text{gap}_{\text{algo}} = \frac{U^* - U_{\text{algo}}}{|U^*|} \times 100\%$$

where $U = \sum w_i \log x_i$. (Note: subtract algo from optimum because we're maximizing.) Use $|U^*|$ to handle the sign.

Plus wall-clock. Same reporting schema as the other experiments.
