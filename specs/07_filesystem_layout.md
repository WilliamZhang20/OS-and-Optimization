# Experiment 7 — Filesystem Layout as Read-Seek Minimization

## OS concept
Choose physical disk positions for logical file blocks. Allocation policies such as contiguous allocation, fragmented first-fit allocation, and hot-block grouping trade locality, fragmentation, and access cost.

## Optimization formulation

### Inputs
- Logical blocks \(B = \{0,\dots,n-1\}\).
- Files, each represented as an ordered list of blocks.
- A read trace \(\sigma = (\sigma_1,\dots,\sigma_T)\).
- Initial head position \(h_0\).

### Decision variables
- \(p_b \in \{0,\dots,n-1\}\): physical position assigned to logical block \(b\).

### Objective
Minimize read-trace seek distance:

\[
\min |p_{\sigma_1} - h_0| + \sum_{t=2}^{T} |p_{\sigma_t} - p_{\sigma_{t-1}}|
\]

### Constraints
1. **Unique placement:** all block positions are distinct.
2. **Fixed disk size:** each logical block occupies exactly one physical position.

## Baselines
- **Contig**: place every file contiguously in file-id order.
- **FragFF**: deterministic fragmented first-fit-style placement using a seeded shuffle.
- **Hotness**: place the most frequently read blocks closest to the initial head.

## Metric
Total trace seek distance vs CP-SAT optimum.
