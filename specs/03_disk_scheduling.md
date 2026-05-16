# Experiment 3 — Disk Head Scheduling as a TSP Variant

## OS concept
Given a set of cylinder access requests and a current disk-head position, choose the visit order that minimizes total head movement (seek distance). Classical algorithms: **FCFS**, **SSTF** (shortest seek time first), **SCAN** ("elevator"), **C-SCAN**.

## Optimization formulation

### Inputs
- Cylinders $0, \dots, M-1$ (we use $M = 200$).
- Current head position $h_0 \in \{0, \dots, M-1\}$.
- Request set $R = \{r_1, \dots, r_n\} \subseteq \{0, \dots, M-1\}$ (no duplicates).

### Decision variables
A permutation $\pi$ of $R$ — equivalently, a directed Hamiltonian path on nodes $\{h_0\} \cup R$ starting at $h_0$ with no return arc.

In CP-SAT, encode with `AddCircuit` on a graph with:
- Nodes $V = \{0\} \cup \{1, \dots, n\}$ where node $0$ represents $h_0$ and node $i$ represents $r_i$.
- A dummy zero-cost arc from every request node back to $0$ (so we model an open path, not a tour).
- Arc literal $a_{uv} \in \{0,1\}$ for each $(u,v)$.

### Objective
$$\min \; \sum_{(u,v) \in E} d(u,v) \cdot a_{uv}$$

where $d(u, v) = |\text{pos}(u) - \text{pos}(v)|$ for real arcs and $d(u, 0) = 0$ for dummy return arcs.

### Constraints
- `AddCircuit` enforces that the selected arcs form a single Hamiltonian circuit on $V$, which (with zero-cost returns) is equivalent to a Hamiltonian path from $h_0$ over all requests.

### Why optimum is non-trivial
With one-dimensional cylinder coordinates and a free endpoint, the optimum is **not** simply "sort by distance and serve" (SSTF) — SSTF is provably suboptimal (it can backtrack repeatedly). The 1-D TSP with a fixed start has an $O(n^2)$ DP, but we use CP-SAT for uniformity with the other experiments.

## Workload generator

Three problem sizes: $n \in \{10, 50, 200\}$ request counts.

| Regime | Request distribution |
|---|---|
| `uniform` | $r_i \sim U\{0, \dots, 199\}$, unique |
| `clustered` | 3 clusters, centers $\sim U\{0,\dots,199\}$, members $\sim \mathcal{N}(\text{center}, 10)$ clipped |
| `localized` | $r_i \sim \mathcal{N}(h_0, 30)$ clipped to $[0, 199]$, unique |

Head $h_0 \sim U\{0, \dots, 199\}$ per instance. 30 seeds per $(n, \text{regime})$ → 270 instances.

## Baselines (classical OS algorithms)
- **FCFS** — serve in arrival order (we use the order in which generated).
- **SSTF** — always jump to the nearest unserved request.
- **SCAN** — head moves in one direction (toward higher cylinder), serving requests; reverses at extreme.
- **C-SCAN** — head moves in one direction, jumps back to 0, continues.

## Solver
OR-Tools **CP-SAT** with `AddCircuit`. Time limit: 60 s.

## Metric
Total seek distance vs OPT. Optimality gap %, wall-clock. Same reporting schema.
