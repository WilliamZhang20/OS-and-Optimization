# Experiment 9 — Real-Time Preemptive Scheduling as Missed-Deadline Minimization

## OS concept
Schedule periodic real-time jobs on one preemptive CPU. Classical policies include **EDF** (earliest deadline first), **RM** (rate-monotonic), **DM** (deadline-monotonic), and **LLF** (least laxity first).

## Optimization formulation

### Inputs
- Periodic tasks \(i = 1,\dots,n\).
- Each task has period \(T_i\), execution time \(C_i\), and relative deadline \(D_i \le T_i\).
- Finite scheduling horizon \(H\).

Each task releases jobs at times \(0, T_i, 2T_i,\dots\). A job released at \(r\) has absolute deadline \(r + D_i\).

### Decision variables
- \(x_{j,t} \in \{0,1\}\): job \(j\) executes in time slot \(t\).
- \(m_j \in \{0,1\}\): job \(j\) misses its deadline.

### Objective
Minimize deadline misses:

\[
\min \sum_j m_j
\]

### Constraints
1. **CPU capacity:** at most one job runs in each slot.
2. **Release/deadline window:** a job can execute only between release and deadline.
3. **Completion or miss:** each job either receives exactly \(C_i\) units of service or is dropped/missed with no service counted.

The implementation also adds an incumbent cap from the best classical baseline. If EDF/RM/DM/LLF already achieve zero misses, the optimum is certified immediately without invoking CP-SAT.

## Baselines
- **EDF**: dynamic priority by earliest absolute deadline.
- **RM**: static priority by shortest period.
- **DM**: static priority by shortest relative deadline.
- **LLF**: dynamic priority by least remaining laxity.

## Metric
Missed deadlines vs CP-SAT optimum.
