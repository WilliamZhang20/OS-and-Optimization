# Board Summary — Experiments 6–9

Run: `results/results_exp6_9.csv`  
Summary: `results/summary_exp6_9.csv`  
Figures: `figures/board_exp6_9/`

225 scenarios, 1035 algorithm rows, 0 failed rows. Five seeds per workload cell.

## Headline Mean Optimality Gap

| Experiment | Best classical | Worst classical |
|---|---:|---:|
| 6 — Multicore P-Fair lag | PFair — 211.21% | GEDF — 399.18% |
| 7 — Filesystem block layout | Contig — 16.04% | FragFF — 94.14% |
| 8 — Buffered write-back I/O | LRU-WB — 43.62% | WriteThrough — 139.47% |
| 9 — Preemptive real-time CPU | DM — 17.42% | LLF — 90.57% |

## Gap by Problem Size

### Exp 6 — Multicore Scheduling

| n | GEDF | PFair | WRR |
|---:|---:|---:|---:|
| 4 | 556.4% | 416.8% | 427.6% |
| 8 | 330.0% | 110.3% | 114.9% |
| 12 | 311.1% | 106.5% | 110.5% |

### Exp 7 — Filesystem Layout

| blocks | Contig | FragFF | Hotness |
|---:|---:|---:|---:|
| 6 | 9.1% | 64.9% | 34.3% |
| 8 | 6.8% | 87.3% | 35.9% |
| 10 | 32.2% | 130.2% | 52.4% |

### Exp 8 — Buffered Write-Back I/O

| T | FIFO-WB | LRU-WB | Periodic | WriteThrough |
|---:|---:|---:|---:|---:|
| 40 | 36.2% | 34.0% | 73.3% | 108.8% |
| 120 | 51.7% | 46.0% | 100.7% | 149.6% |
| 400 | 58.0% | 50.9% | 106.0% | 160.1% |

### Exp 9 — Real-Time Preemptive Scheduling

| n | DM | EDF | LLF | RM |
|---:|---:|---:|---:|---:|
| 4 | 29.2% | 46.9% | 70.8% | 60.7% |
| 8 | 13.6% | 89.6% | 131.4% | 14.4% |
| 12 | 9.5% | 49.9% | 69.5% | 9.7% |

## Interpretation

- P-Fair is the best multicore baseline, but the offline lag-minimizing schedule still has a large advantage.
- Contiguous file allocation is a strong default for these sequential/mixed traces; fragmented first-fit is consistently costly.
- Write-back buffering matters: LRU-WB roughly halves the gap of write-through, while periodic full flushes are much weaker on hot-set workloads.
- For the real-time experiment, deadline-monotonic beats EDF under the missed-deadline-count objective because OPT can effectively choose which jobs to abandon in overloaded windows, while EDF keeps serving urgent jobs even when that choice may increase the number of misses.

## Solver Caveat

Exp 9 used a 10-second CP-SAT cap. OPT status was `OPTIMAL` on 28/45 instances and `FEASIBLE` on 17/45 instances, so some real-time gaps are against the best incumbent found within the cap. Experiments 6 and 7 closed all OPT instances; experiment 8 uses a closed-form Belady-style optimum.
