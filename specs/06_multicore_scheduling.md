# Experiment 6 — Multicore Scheduling as P-Fair Lag Minimization

## OS concept
Schedule periodic tasks on identical CPU cores. Classical baselines include global EDF, weighted round-robin, and a greedy P-Fair rule.

## Optimization formulation

### Inputs
- Tasks \(i = 1,\dots,n\).
- Each task has period \(T_i\) and execution budget \(C_i\).
- Scheduling horizon \(H\).
- Number of cores \(m\).

### Decision variables
- \(x_{i,t} \in \{0,1\}\): task \(i\) runs during slot \(t\).

### Objective
Minimize total absolute lag from each task's ideal fluid schedule:

\[
\min \sum_{i,t} |T_i \cdot \sum_{\tau \le t} x_{i,\tau} - C_i(t+1)|
\]

This is the P-Fair idea in optimization form: keep actual discrete service close to ideal fractional service.

### Constraints
1. **Core capacity:** \(\sum_i x_{i,t} \le m\) for every slot.
2. **Demand completion:** each task receives its horizon demand \(H C_i / T_i\).
3. **No parallel execution of one task:** encoded by one binary variable per task per slot.

## Baselines
- **GEDF**: pick jobs with earliest implicit periodic deadlines.
- **WRR**: schedule tasks with the lowest served/demand ratio.
- **PFair**: schedule tasks with largest positive fluid-service deficit.

## Metric
Total scaled absolute lag vs the CP-SAT optimum.
