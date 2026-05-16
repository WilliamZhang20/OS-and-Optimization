# Experiment 4 — Page Replacement as Cache Miss Minimization

## OS concept
Given a fixed-size page cache and a sequence of page references, decide which page to evict on each miss to minimize total page faults. Classical algorithms: **FIFO**, **LRU**, **Clock** (second-chance).

## Optimization formulation

### Inputs
- Page universe $P$ with $|P| = m$.
- Reference string $\sigma = (\sigma_1, \dots, \sigma_T)$ with $\sigma_t \in P$.
- Cache size $k \in \mathbb{Z}_{> 0}$, $k < m$.

### Decision variables
- $x_{p,t} \in \{0, 1\}$ — page $p$ is in cache at the end of step $t$, for $p \in P$, $t \in \{0, \dots, T\}$.
- $f_t \in \{0, 1\}$ — step $t$ is a page fault (requested page not in cache at start of step $t$).

### Objective
$$\min \; \sum_{t=1}^{T} f_t$$

### Constraints
1. **Initial cache empty:** $x_{p, 0} = 0 \quad \forall p$.
2. **Cache size:** $\sum_{p \in P} x_{p, t} \le k \quad \forall t$.
3. **Requested page is in cache after access:** $x_{\sigma_t, t} = 1 \quad \forall t \ge 1$.
4. **Fault iff requested page was not present:** $f_t = 1 - x_{\sigma_t, t-1}$.
5. **No spurious loads:** $x_{p, t} \le x_{p, t-1} + [\![p = \sigma_t]\!] \quad \forall p, t \ge 1$
   (a page can only enter the cache by being requested).

### Closed-form optimum: Belady's MIN / OPT
Belady (1966) proved the optimal offline policy: **on a miss, evict the page whose next use is farthest in the future** (evict permanently if it has no future use). This runs in $O(T \cdot k)$ and gives the provable optimum.

We compute the optimum two ways:
1. **Belady directly** — fast reference.
2. **ILP via OR-Tools CP-SAT** — for completeness, to confirm the ILP formulation is correct (matches Belady on small instances $T \le 200$).

## Workload generator

Cache size $k \in \{3, 5, 10\}$. Page universe $|P| = 20$. Reference string length $T \in \{50, 200, 1000\}$.

| Regime | Reference string distribution |
|---|---|
| `uniform` | $\sigma_t \sim U(P)$ |
| `looping` | repeating cycle of length $|P|/2$ (forces near-worst-case for LRU when cycle $> k$) |
| `zipfian` | $\sigma_t \sim$ Zipf($\alpha = 1.2$) over $P$ |

30 seeds per $(k, T, \text{regime})$ → 810 instances total. ILP only run for $T \le 200$ as a correctness check.

## Baselines (classical OS algorithms)
- **FIFO** — evict the page that entered the cache earliest.
- **LRU** — evict the page that has been unused the longest.
- **Clock** (second-chance) — circular list with reference bits; standard approximation to LRU.

## Solver
- **Belady's OPT** — direct, $O(T \cdot k)$.
- **OR-Tools CP-SAT** — ILP above, $T \le 200$ only (sanity check).

## Metric
Page faults vs Belady OPT. Gap % and wall-clock. Same reporting schema.
