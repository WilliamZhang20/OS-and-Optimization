# Experiment 2 — Memory Allocation as Bin Packing

## OS concept
Static memory allocation: place a set of fixed-size allocation requests into fixed-capacity memory regions ("bins"). Classical OS heuristics: **First-Fit**, **Best-Fit**, **Buddy system**.

We model the "how many regions of capacity $B$ are needed to fit all requests" question — equivalent to **1-D bin packing**.

## Optimization formulation

### Inputs
- Items $I = \{1, \dots, n\}$ with sizes $s_i \in \mathbb{Z}_{> 0}$, $s_i \le B$.
- Bin capacity $B \in \mathbb{Z}_{> 0}$.
- Bin upper bound $m$ (set to $n$ — always enough).

### Decision variables
- $x_{ij} \in \{0, 1\}$ — item $i$ placed in bin $j$.
- $y_j \in \{0, 1\}$ — bin $j$ used.

### Objective
$$\min \; \sum_{j=1}^{m} y_j$$

### Constraints
1. **Each item placed exactly once:** $\sum_{j=1}^{m} x_{ij} = 1 \quad \forall i$.
2. **Bin capacity:** $\sum_{i=1}^{n} s_i \cdot x_{ij} \le B \cdot y_j \quad \forall j$.
3. **Symmetry breaking** (helps the solver): $y_j \ge y_{j+1} \quad \forall j < m$.

### Complexity
Bin packing is NP-hard. First-Fit Decreasing has a worst-case ratio of $11/9 \cdot \text{OPT} + 6/9$.

## Workload generator

Three problem sizes: $n \in \{20, 100, 500\}$. Bin capacity fixed at $B = 100$.

| Regime | Item size distribution |
|---|---|
| `uniform` | $s_i \sim U\{10, \dots, 60\}$ |
| `bimodal` | 50% from $U\{5, 15\}$, 50% from $U\{45, 55\}$ |
| `pareto`  | $s_i \sim \text{Pareto}(\text{shape}=1.5)$ clipped to $[5, 80]$ |

30 seeds per $(n, \text{regime})$ → 270 instances.

## Baselines (classical OS algorithms)
- **First-Fit (FF)** — place each item in the first bin that fits.
- **Best-Fit (BF)** — place each item in the bin with the smallest remaining capacity that still fits.
- **First-Fit Decreasing (FFD)** — sort items by size descending, then FF. (Standard offline baseline.)
- **Buddy system** — pad each item up to the next power of two, then place in a buddy allocator with block size = $B$ rounded up to next power of two. Report bins-used = max buddy depth reached. *(Note: buddy allocates power-of-two blocks within a fixed memory region; we adapt it by treating each bin as a buddy region and counting how many regions are needed.)*

## Solver
OR-Tools **CP-SAT**. Time limit: 60 s per instance.

## Metric
Optimality gap as % over OPT (or best CP-SAT bound), plus wall-clock. Same reporting schema as Experiment 1.
