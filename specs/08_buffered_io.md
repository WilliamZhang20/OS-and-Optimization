# Experiment 8 — Buffered Write-Back I/O as Dirty-Block Eviction

## OS concept
A write-back buffer coalesces repeated writes to the same block. When the buffer is full, the driver or OS must choose a dirty block to flush. The choice determines how many physical disk writes occur.

## Optimization formulation

### Inputs
- Write stream \(\sigma = (\sigma_1,\dots,\sigma_T)\).
- Dirty-buffer capacity \(k\).
- Block universe size \(m\).

### State
- Dirty buffer \(D_t \subseteq \{0,\dots,m-1\}\), with \(|D_t| \le k\).

### Objective
Minimize physical writes:

\[
\min \text{eviction flushes} + |D_T|
\]

Repeated writes to a dirty block already in the buffer are coalesced and add no physical write until eviction or final flush.

### Offline optimum
The optimum uses a Belady-style eviction rule: when forced to evict, flush the dirty block whose next write is farthest in the future, or never appears again.

## Baselines
- **WriteThrough**: every logical write becomes a physical write.
- **FIFO-WB**: write-back buffer with FIFO dirty-block eviction.
- **LRU-WB**: write-back buffer with least-recently-written eviction.
- **Periodic**: simple driver-style batching that flushes the whole buffer periodically.

## Metric
Physical disk writes vs offline optimum.
