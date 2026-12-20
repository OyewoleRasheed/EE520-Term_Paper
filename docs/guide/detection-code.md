# Phase 2: how the code works

All of phase 2 lives in [`detection/`](../../detection/). It is plain Python with numpy, scipy and
pandas. The course requires the Newton–Raphson power flow and the WLS estimator to be derived and
coded by hand, so no power-system library is used: MATPOWER appears only as a saved reference run.
The code is covered by 51 tests.

This page explains how the pieces fit, then each method with its equations, naming the function that
implements it. The results themselves are on the [results page](results.md). To run the code, see
[`README.md`](../../README.md).

## The pipeline

```mermaid
flowchart TD
    MK["market_model/ results<br/>(phase 1 schedules)"] --> SC["schedules.py<br/>reads the cleared schedules"]
    MP["matpower/<br/>case33bw.m and the saved MATPOWER run"] --> NW
    PA["paths.py<br/>where every file lives"] -.-> NW
    PA -.-> SC
    NW["network.py<br/>feeder, bases, downstream sets D(b) and T(b)"] --> AC["acpf.py<br/>Newton–Raphson AC power flow:<br/>what the meters really read"]
    NW --> LD["lindistflow.py<br/>LinDistFlow and the loss estimate L̂:<br/>what the operator predicts"]
    SC --> AC
    SC --> LD
    AC --> WL["wls.py<br/>WLS estimator, chi-square alarm,<br/>honest-day calibration"]
    LD --> WL
    WL --> CL["claims.py<br/>smallest false claim that raises the alarm"]
    AC --> CL
    subgraph runners["One runner per objective, each writing detection/results/"]
        R1["run_objective1.py"]
        R2["run_objective2.py"]
        R3["run_objective3.py"]
        R4["run_objective4.py"]
    end
    AC --> R1
    LD --> R2
    WL --> R3
    CL --> R4
```

The idea in one line: the **AC power flow** plays the real feeder and produces the meter readings, while
the **operator** only has the market's LinDistFlow model and the schedules. The **estimator** compares
the two, and the **claim search** asks how large a false negawatt claim must be before that comparison
raises an alarm.

## The files

| File | Job | Main functions | Tested by |
|---|---|---|---|
| `paths.py` | where the inputs and results live | `paths.CASE33BW`, `paths.MATPOWER_REPORT`, `paths.MARKET` | every test, indirectly |
| `network.py` | branch data in per unit, the bus admittance matrix, the downstream sets, the nominal loads | `network.load_network`, `network.make_network`, `network.ybus`, `network.nominal_loads` | `test_network.py` |
| `matpower_report.py` | reads the saved MATPOWER report | `matpower_report.read_report` | `test_objective1.py` |
| `acpf.py` | Newton–Raphson AC power flow | `acpf.solve_acpf`, `acpf.jacobian`, `acpf.power_injections` | `test_acpf.py` |
| `schedules.py` | reads the market's results | `schedules.load_schedule` | `test_schedules.py` |
| `lindistflow.py` | the operator's model and the loss estimate | `lindistflow.lindistflow`, `lindistflow.loss_estimate_kw` | `test_lindistflow.py` |
| `wls.py` | the estimator, the alarm and the calibration | `wls.build_estimator`, `wls.Estimator`, `wls.chi2_threshold`, `wls.calibrate` | `test_wls.py`, `test_objective3.py` |
| `claims.py` | the false-claim search | `claims.ClaimModel`, `claims.first_alarm`, `claims.smallest_claim_kw`, `claims.closed_form_claim_kw`, `claims.smallest_group_factor` | `test_claims.py` |
| `plotstyle.py` | one shared style for every figure | `plotstyle.figure`, `plotstyle.save` | used by the runners and `guide_figures.py` |
| `run_objective1.py` | objective 1: NR against MATPOWER | `run_objective1.validate` | `test_objective1.py` |
| `run_objective2.py` | objective 2: LinDistFlow error | `run_objective2.solve_schedule`, `run_objective2.hidden_violations`, `run_objective2.analyse_run` | `test_objective2.py` |
| `run_objective3.py` | objective 3: the estimator on an honest day | `run_objective3.tables` | `test_objective3.py` |
| `run_objective4.py` | objective 4: detectability of false claims | `run_objective4.scenario1`, `run_objective4.scenario2`, `run_objective4.scenario3` | `test_objective4.py` |
| `guide_figures.py` | three extra figures for objectives 1 and 2, drawn from the committed CSVs | `guide_figures.flow_gap`, `guide_figures.plot_nr_vs_matpower`, `guide_figures.plot_flow_gap`, `guide_figures.plot_loading` | `test_guide_figures.py` |

## 1. The network and its bases

- **Bases.** S_base is 10,000 kW (10 MVA) and V_base is 12.66 kV, so Z_base = 12.66² / 10 = 16.0276 Ω.
  `network.load_network` reads the resistances and reactances in ohms from
  `33_bus_branch_data.csv` and divides them by Z_base.
- **The admittance matrix** holds series branches only, because the case has no line charging and no
  shunts (`network.ybus`).
- **Downstream sets.** The feeder is radial with bus 1 at the root, so every branch b has:
  - D(b), the buses below it, its own to-bus included;
  - T(b), the branch itself and every branch below it.

  `network.make_network` builds both. They make every later formula short: a LinDistFlow branch flow
  is a sum over D(b), and a meter's loss correction is a sum over T(b).

## 2. Newton–Raphson AC power flow

`acpf.solve_acpf` solves the full AC power flow in polar form, following Saadat [9].
- **Buses.** Bus 1 is the slack bus (|V| = 1 pu, θ = 0). Every other bus is a PQ bus whose specified
  injection is minus its load, in per unit.
- **Injections.** With $Y_{ik} = G_{ik} + jB_{ik}$ and $\theta_{ik} = \theta_i - \theta_k$, the power
  injected at bus i is

```math
P_i = \sum_k |V_i||V_k|\,(G_{ik}\cos\theta_{ik} + B_{ik}\sin\theta_{ik}), \qquad
Q_i = \sum_k |V_i||V_k|\,(G_{ik}\sin\theta_{ik} - B_{ik}\cos\theta_{ik})
```

The Jacobian (`acpf.jacobian`) is derived term by term. For $k \ne i$ only the k-th term of each sum
depends on $\theta_k$ or $|V_k|$:

```math
\begin{aligned}
\frac{\partial P_i}{\partial \theta_k} &= |V_i||V_k|\,(G_{ik}\sin\theta_{ik} - B_{ik}\cos\theta_{ik}), &
\frac{\partial P_i}{\partial |V_k|} &= |V_i|\,(G_{ik}\cos\theta_{ik} + B_{ik}\sin\theta_{ik}),\\
\frac{\partial Q_i}{\partial \theta_k} &= -|V_i||V_k|\,(G_{ik}\cos\theta_{ik} + B_{ik}\sin\theta_{ik}), &
\frac{\partial Q_i}{\partial |V_k|} &= |V_i|\,(G_{ik}\sin\theta_{ik} - B_{ik}\cos\theta_{ik}).
\end{aligned}
```

On the diagonal every term depends on $\theta_i$. Collecting the sums back into $P_i$ and $Q_i$ gives

```math
\frac{\partial P_i}{\partial \theta_i} = -Q_i - B_{ii}|V_i|^2, \quad
\frac{\partial P_i}{\partial |V_i|} = \frac{P_i}{|V_i|} + G_{ii}|V_i|, \quad
\frac{\partial Q_i}{\partial \theta_i} = P_i - G_{ii}|V_i|^2, \quad
\frac{\partial Q_i}{\partial |V_i|} = \frac{Q_i}{|V_i|} - B_{ii}|V_i|.
```

The full derivation, step by step, is in the docstring at the top of [`acpf.py`](../../detection/acpf.py).

- **Iteration.** The unknowns are $x = [\theta_2, \dots, \theta_n, |V_2|, \dots, |V_n|]$. Each step
  solves $J\,\Delta x = \Delta$ for the mismatch $\Delta = [P^{sp} - P(x);\ Q^{sp} - Q(x)]$ and updates
  $x \leftarrow x + \Delta x$.
- **Stopping.** It stops when every mismatch is at most $10^{-8}$ pu, and raises `NotConverged` if 20
  iterations are not enough.
- **Starting point.** It starts flat (all voltages 1 pu, all angles 0), or warm from another solution.
  Warm starts make objective 4's tens of thousands of solves fast.
- **Branch flows.** These follow from the voltages: $I = (V_f - V_t)/z$, the sending-end power is
  $V_f I^*$, and the branch loss is the sending-end power plus the receiving-end power.
- **Self-check.** Every solve records its final mismatch, and the runners also check that generation
  equals load plus losses.

The solver is validated against the saved MATPOWER run [10] in objective 1, on the
[results page](results.md).

## 3. The operator's model: LinDistFlow and the loss estimate

The operator clears and checks the market with **LinDistFlow** [5], the market's own network model.
`lindistflow.lindistflow` reproduces the market's saved flows and voltages exactly. Each branch carries
the sum of the net loads below it, and the squared voltage $v = |V|^2$ drops along it:

```math
P_b = \sum_{k \in D(b)} p_k, \qquad Q_b = \sum_{k \in D(b)} q_k, \qquad
v_{\text{to}(b)} = v_{\text{from}(b)} - 2\,(r_b P_b + x_b Q_b), \qquad v_1 = 1 .
```

There are no losses in it. The **loss estimate** $\hat{L}$ (`lindistflow.loss_estimate_kw`) puts back
the loss term that LinDistFlow drops from DistFlow, evaluated at the LinDistFlow flows:

```math
\hat{L}_e = \frac{r_e\,(P_e^2 + Q_e^2)}{v_{\text{from}(e)}} .
```

This gives two operators, which differ only in what they expect a meter on branch b to read:
- **the baseline operator (LinDistFlow only)** expects $P_b$;
- **the loss-corrected operator (LinDistFlow + $\hat{L}$)** expects $P_b + \sum_{e \in T(b)} \hat{L}_e$,
  which adds the estimated losses of the branch and everything below it.

## 4. The WLS estimator and the alarm

`wls.build_estimator` builds one estimator per operator, meter setup, pseudo-measurement accuracy and
interval. Everything in it is linear in the state, following the distribution-state-estimation
approach reviewed in [8].

- **State:** the net P of buses 2–33, so 32 values in kW.
- **Measurements:**
  - **32 pseudo-measurements,** one per bus: the market's scheduled net P. This is all the operator
    knows about each user in real time.
  - **1 or 5 real meters,** each reading the sending-end P of one branch: the substation meter on
    branch 1–2 alone, or five meters on branches 1–2, 2–19, 3–23, 6–26 and 6–7. Their readings come
    from the AC power flow, so they include the real losses.
- **Model:** $h = Hx + c$, with $H = [I;\ A]$. Row b of A marks the buses in D(b). The offset c is 0 on
  the pseudo rows, and on a meter row it is the operator's loss correction (0 for the baseline).
- **Accuracy (σ):**
  - a pseudo-measurement's σ is p × |the user's own net load|, with the net load floored at 1 kW (so
    σ is at least p kW), for p = 2%, 5%, 10% and 20%;
  - a meter's σ is 1% of its predicted reading.

With $W = \mathrm{diag}(1/\sigma^2)$, the estimate and the test statistic are

```math
\hat{x} = (H^\top W H)^{-1} H^\top W (z - c), \qquad
J = \sum_i \frac{(z_i - (H\hat{x})_i - c_i)^2}{\sigma_i^2} .
```

- **The alarm.** It goes off when J exceeds the chi-square threshold at α = 0.05, with as many degrees
  of freedom as meters (measurements minus states): 3.84 for the substation meter alone, and 11.07 for
  five meters (`wls.chi2_threshold`).
- **Honest-day calibration** (`wls.calibrate`). If the honest day (everyone follows its schedule)
  alarms in any of its 48 intervals, the operator's model is too far from the real feeder for that
  setup. Every meter's σ is then widened by its largest honest prediction error $e_b$ over the day:

```math
\sigma_b \leftarrow \sqrt{\sigma_b^2 + e_b^2}, \qquad e_b = \max_t \lvert z_b - h_b(x_\text{sched}) \rvert .
```

## 5. The false-claim search

A false claim of c kW at bus k means the user sold a negawatt it never delivered: its real load is
c kW above its schedule, with Q unchanged. The operator still uses the schedule as the user's
pseudo-measurement. The question is the smallest c that raises the alarm. Two methods answer it.

**Approach A: the full AC chain** (`claims.smallest_claim_kw`). For each trial c:
1. re-solve the AC power flow with the extra load (`claims.ClaimModel`, warm-started from the honest
   solution and cached);
2. read the meters;
3. run the estimator;
4. test the alarm.

`claims.first_alarm` scans c in 1 kW steps up to 500 kW, then bisects the first step that alarms down
to 0.01 kW. The scan comes first because J(c) can dip before it rises, so plain bisection could miss
the first alarm. If nothing alarms by 500 kW, the threshold is reported as "> 500".

**Approach B: the closed form** (`claims.closed_form_claim_kw`). If the meters responded linearly, a
claim would move the readings as $z(c) = z_0 + c\,d$, where d marks the meters whose D(b) holds bus k.
Let $G = H^\top W H$ and $M = I - H G^{-1} H^\top W$, the matrix that maps measurements to residuals.
With $\rho_0 = M(z_0 - c_\text{off})$ the honest residual and $\tilde{d} = M d$, J becomes a parabola in c:

```math
J(c) = J_0 + 2c\beta + c^2\alpha, \qquad \alpha = \tilde{d}^\top W \tilde{d}, \qquad \beta = \tilde{d}^\top W \rho_0 ,
```

and the threshold is its smallest positive root at the alarm level. Approach B is kept as a
cross-check. **The gap between A and B is the nonlinearity:** a real claim also raises the losses
upstream of it, which the linear model leaves out.

**Groups of claims** (`claims.smallest_group_factor`). Every member of a group claims f times the
negawatts it actually sold. f is scanned in steps of 0.05 up to 10, then bisected to 0.0001. If f is
above 1, the whole group could deliver nothing without raising the alarm.

**Study intervals.** The searches run at intervals 7 and 39: the night interval 7, with 19 sellers, and the
evening peak interval 39, with a single seller.

## The tests

How to run them is in [`README.md`](../../README.md). What each file checks:

- **`test_network.py`:**
  - the bases;
  - the branch data against `case33bw.m`;
  - the downstream sets of the five metered branches;
  - the admittance matrix;
  - the nominal loads.
- **`test_acpf.py`:**
  - the hand-coded Jacobian against finite differences;
  - flat voltages at no load;
  - a two-bus case against its closed-form solution;
  - reversed flow when a bus exports;
  - generation equals load plus losses at nominal load;
  - `NotConverged` when the iteration limit is hit;
  - warm and flat starts reach the same solution.
- **`test_objective1.py`:** reading the MATPOWER report, and every bus and branch matching it within the
  report's rounding.
- **`test_schedules.py`:**
  - the array shapes and the empty slack bus;
  - the CES split, at buses 18, 22, 25 and 33 only;
  - the negawatt facts (19 sellers at interval 7, one at interval 39);
  - the branch limits;
  - the market's flows on the metered branches.
- **`test_lindistflow.py`:** LinDistFlow reproduces the market's flows and voltages, and the loss
  estimate matches a two-bus hand calculation and known values.
- **`test_objective2.py`:**
  - the hidden-violation rule;
  - the self-check at all 96 operating points;
  - known AC losses at three points;
  - a reverse flow keeps its sign in both models.
- **`test_wls.py`:**
  - the chi-square thresholds;
  - the structure of H;
  - consistent data gives back the schedule exactly with J = 0;
  - a gross error on any meter raises the alarm;
  - the pseudo σ uses the absolute value and the floor;
  - the meter σ and the loss offsets;
  - widening changes the meters only.
- **`test_objective3.py`:** the honest day raises no alarm after calibration, for every operator, setup
  and accuracy.
- **`test_claims.py`:**
  - the scan-then-bisect search (an increasing J, a first alarming window, an alarm at the first point,
    no alarm at all);
  - approaches A and B agree exactly when the readings are linear;
  - the readings cache;
  - a 500 kW claim still converges;
  - group claims add up.
- **`test_objective4.py`:**
  - small runs of scenarios 1 and 2;
  - "> 500" thresholds are written and plotted;
  - the calibration state appears in every result row;
  - scenario 3 keeps α;
  - the operator figure states each panel's calibration;
  - the AC self-check over every claim solve.
- **`test_guide_figures.py`:**
  - the flow gap is AC minus LinDistFlow, and equals the downstream losses;
  - each of the three extra figures is written.

## References

[5] M. E. Baran and F. F. Wu, "Network reconfiguration in distribution systems for loss reduction and
load balancing," *IEEE Trans. Power Del.*, vol. 4, no. 2, 1989.

[8] A. Primadianto and C.-N. Lu, "A review on distribution system state estimation," *IEEE Trans.
Power Syst.*, vol. 32, no. 5, 2017.

[9] H. Saadat, *Power System Analysis*, 3rd ed. PSA Publishing, 2010.

[10] R. D. Zimmerman, C. E. Murillo-Sánchez, and R. J. Thomas, "MATPOWER: Steady-state operations,
planning, and analysis tools for power systems research and education," *IEEE Trans. Power Syst.*,
vol. 26, no. 1, 2011.
