# Results of the four objectives

This page goes through the four objectives of the term paper one at a time. For each it gives:
- the aim, as stated in the proposal;
- what was built and run, with the functions, tests and commands needed to check it;
- the results, with the file each number comes from;
- a discussion of what the results mean.

It ends with the answer to the proposal's two questions and the limits of the study.

How the code computes them is on the [code page](detection-code.md). The schedules come from a market
model built in separate work, which is not part of this repository; its saved outputs are in
[`market_model/`](../../market_model/).

## What the proposal set out to do

The proposal [`proposal/proposal.tex`](../../proposal/proposal.tex) named two gaps in the
peer-to-peer kilowatt and negawatt market it studies:

1. **The cleared schedules are not validated against AC power flow.** The market's network model,
   LinDistFlow, leaves out the branch losses, "so limit violations in the actual network may go
   unreported". AC-constrained kilowatt markets exist [7], but this market had never been checked
   against an exact AC power flow.
2. **The delivery of a negawatt trade is not verified.** The market clears when the reductions sold
   equal those bought, but nothing checks that a seller really reduced. In real time the operator
   sees only a few feeder meters; smart-meter data arrive late [8]. "The omitted losses raise the
   measured flows just as an undelivered reduction does, so a false claim may hide in the model error,
   especially near the substation, where the omitted losses accumulate."

It then set four objectives, quoted here:

1. "To develop a Newton–Raphson AC power flow solver for the IEEE 33-bus system, derived from first
   principles, and to validate it against MATPOWER."
2. "To quantify the error of LinDistFlow on the market's cleared schedules in bus voltages, branch
   flows, losses and branch-limit violations."
3. "To develop a Weighted Least Squares (WLS) state estimator based on the operator's LinDistFlow
   model, with bad-data detection."
4. "To find, at every bus, the smallest false nW claim that the estimator detects, and how it depends
   on the user's location on the feeder."

## How to read the numbers

- **Two operators** are compared:
  - the loss-corrected operator (LinDistFlow + $\hat{L}$) adds its own loss estimate to what it expects
    each meter to read;
  - the baseline operator (LinDistFlow only) does not.
- **Two meter setups:**
  - the substation meter, on branch 1–2 alone;
  - five meters, on branches 1–2, 2–19, 3–23, 6–26 and 6–7.
- **p is the accuracy of the pseudo-measurements**, the operator's per-user schedule: 2%, 5%, 10% or
  20% of each user's own net load.
- **Two study intervals:**
  - interval 7 is at night, with 19 sellers of negawatts who sell 137.1 kW in total;
  - interval 39 is the evening peak, with a single seller at bus 11 who sells 7.75 kW.
- **Best case for the operator.** Every detection threshold here is a deterministic best case: the
  meters have no noise, and honest users follow their schedules exactly. Meter noise was not modelled;
  it would add to the meters' σ and is expected to make a false claim easier to hide, but this study did
  not test it.

---

## Objective 1: Newton–Raphson, validated against MATPOWER

### Aim

A Newton–Raphson AC power flow derived from first principles, matching a MATPOWER run of the same case
to that run's printed rounding:
- every bus |V| within 0.0005 pu and θ within 0.0005°;
- branch P and Q within 0.005 MW and 0.005 MVAr;
- branch losses within 0.0005 MW;
- total losses of 0.203 MW;
- the minimum voltage at bus 18.

It must also pass a self-check at every operating point used later: a final mismatch below
$10^{-8}$ pu, and generation equal to load plus losses.

### What was built

- **To check it yourself:** from `detection/`, run `run_objective1.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_acpf.py` and `test_objective1.py`). The commands are in the root README.
- **The solver:** `acpf.solve_acpf`, with the Jacobian derived by hand (see the
  [code page](detection-code.md#2-newtonraphson-ac-power-flow)).
- **The comparison:** `run_objective1.validate` compares it with MATPOWER at the case's nominal load.
- **Tests:** `test_acpf.py` checks the solver, including its Jacobian against finite differences;
  `test_objective1.py` checks the match.
- **The figure:** `guide_figures.plot_nr_vs_matpower`, drawn from the committed CSVs.
- **Method notes:**
  - **The reference is the saved MATPOWER report** `matpower/Matpower_Power_Flow_33bus.txt`, not a
    fresh MATPOWER run. MATPOWER is not installed where the work was finished, and a saved run is a
    fixed target, so the check repeats exactly.
  - **The power-balance self-check** (a tolerance of 1e-6, with no unit given) is read as $10^{-6}$ pu,
    which is 0.01 kW. The solver stops when the mismatch reaches $10^{-8}$ pu, which leaves a small
    residual imbalance: at most 0.0002 kW over all of objective 4's solves. That is far below any
    meter's accuracy, but it would fail a $10^{-6}$ kW bound.

### Results

The solver converges from a flat start in 3 iterations. Its headline values against MATPOWER's:

| | Our solver | MATPOWER report |
|---|---|---|
| Total losses | 202.677 kW | 0.203 MW |
| Lowest voltage | 0.91309 pu, at bus 18 | 0.913 pu, at bus 18 |

The MATPOWER report prints voltages, angles and losses to three decimals and flows to two. A printed
0.913 pu can be anything from 0.9125 to 0.9135, so a difference of up to half the last printed digit is
as close a match as the report can show. The comparison at every bus and branch:

| Compared at | Largest difference | Half the report's last digit |
|---|---|---|
| Voltage magnitude, all 33 buses | 0.000496 pu | 0.0005 pu |
| Voltage angle, all 33 buses | 0.000484° | 0.0005° |
| Branch P, both ends of all 32 branches | 0.00485 MW | 0.005 MW |
| Branch Q, both ends of all 32 branches | 0.00493 MVAr | 0.005 MVAr |
| Branch loss, all 32 branches | 0.000446 MW | 0.0005 MW |

![Our Newton–Raphson against the MATPOWER report](../../detection/results/obj1_validation/nr_vs_matpower.png)

- **What it shows.** Left: the voltage at every bus. Right: the loss on every branch, drawn at the bus
  the branch feeds (branch 2–3 at bus 3). Blue is our solver; the orange rings are the MATPOWER report.
  The voltage line breaks where a lateral starts: buses 19, 23 and 26 hang off buses 2, 3 and 6.
- **What to notice.** Every blue point sits inside its ring; the differences in the table are too small
  to see. Most of the losses are on the first branches of the main feeder, which carry the most power:
  51.8 kW on branch 2–3 and 38.2 kW on branch 5–6.

Files are in `detection/results/obj1_validation/`:
- `bus_validation.csv`: columns `vm`, `vm_matpower`, `dvm`, `va_deg`, `va_deg_matpower` and `dva_deg`;
- `branch_validation.csv`;
- `summary.csv`;
- `nr_vs_matpower.png`, the figure above.

### Discussion

Every difference is below half the last printed digit of the MATPOWER report, so the solver agrees with
MATPOWER as closely as the report can show. The three iterations from a flat start are the quadratic
convergence Newton–Raphson should give on a well-conditioned radial feeder. From here on, this solver
plays the real feeder: its sending-end flows are what the meters read in objectives 2–4.

---

## Objective 2: LinDistFlow error on the market's schedules

### Aim

AC power flow on every interval's scheduled injections, for the Base run and the −30% branch-limit
run. Reported:
- **voltage error**, expected to be optimistic, with LinDistFlow above AC;
- **flow error** in P and Q, expected to be close to the downstream losses;
- **losses** per interval and per day, and how well the loss estimate $\hat{L}$ captures them;
- **hidden branch-limit violations**: flows over the limit in AC that LinDistFlow shows within it,
  with each branch's AC loading next to the market's own (`08a`);
- **a voltage-limit check.**

### What was built

- **To check it yourself:** from `detection/`, run `run_objective2.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_lindistflow.py` and `test_objective2.py`). The commands are in the root README.
- **The runs:** 96 AC solves, 48 intervals for each of the two runs, in `run_objective2.solve_schedule`.
  `run_objective2.analyse_run` builds the comparisons.
- **The model check:** `lindistflow.lindistflow` recomputes the market's own flows and voltages and
  matches them exactly (`test_lindistflow.py`).
- **Tests:** `test_objective2.py` tests the violation rule, the self-check at every operating point and
  known losses.
- **Method notes:**
  - `run_objective2.hidden_violations` counts a flow only when it is above its limit by more
    than 0.01 kW. The market leaves some flows exactly at their limit, and without the margin rounding
    noise would count as violations.
  - **The flow-gap and loading figures** show the two findings the first two figures do not.
    `guide_figures.py` draws them, and the figure for objective 1, from the saved CSVs, without
    re-running anything.

### Results

The two runs differ only in their branch limits: the −30% run cuts every P limit to 70%. Their voltages
and losses are almost the same. What the tighter limits change is how close the flows run to those
limits, and that is where the hidden violations appear.

- **Voltage.** LinDistFlow's voltage is higher than the AC voltage at every bus in every interval: in
  Base, 1,536 of 1,536 bus-intervals (`voltage_error.csv`, column `error_pu`). It is never pessimistic,
  in either run.
  - The largest error is 0.0016 pu, at bus 18, interval 40, the far end of the main feeder.
  - The mean error is 0.00064 pu in Base.
  - No AC voltage falls below 0.9 pu, in either run.
- **Flows.** At every branch, the AC sending-end P exceeds the LinDistFlow P by exactly the AC losses
  downstream of that branch (`flow_error.csv`, column `downstream_ac_loss_kw`). So the gap is largest
  on branch 1–2, which carries the losses of the whole feeder (the flow-gap figure below). Q behaves the
  same way: on branch 1–2 the AC Q exceeds the LinDistFlow Q by exactly the feeder's reactive losses.
- **Losses.** The feeder loses 1,617.6 kWh over the Base day (1,616.2 kWh at −30%), which LinDistFlow
  counts as zero. The losses peak at 106.25 kW in interval 39 (`losses.csv`, columns `ac_loss_kw` and
  `lhat_kw`).
- **The loss estimate.** $\hat{L}$ recovers 1,541.0 kWh of the Base day's losses: 95.3%.
- **Hidden violations** (the loading figure below).
  - Base has no hidden violations.
  - The −30% run has 26 hidden violations, all on P limits, on branches 1–2, 3–23 and 23–24. The worst
    is 3.85% above its limit (`hidden_violations.csv`, column `overshoot_pct`). All 26 occur where the
    market loaded the branch to between 96.5% and 100% of its limit (`utilization.csv`, columns
    `market_util` and `ac_util`).
  - In Base one branch sits exactly at its limit: 2–19 at interval 25, carrying a reverse flow back
    toward bus 2. In AC its loading is 0.997, just under the limit.

Files are in `detection/results/obj2_lindistflow_error/`: `summary.csv`, `voltage_error.csv`,
`flow_error.csv`, `losses.csv`, `hidden_violations.csv`, `utilization.csv` and the four figures below.

![LinDistFlow voltage error at interval 39](../../detection/results/obj2_lindistflow_error/voltage_error_t39.png)

- **What it shows.** How much higher LinDistFlow puts each bus voltage than the AC power flow does, at
  the evening peak (interval 39), in both runs. The line breaks where a lateral starts.
- **What to notice.** The error is zero at the substation and grows along each line, to 0.00156 pu at
  the far end of the main feeder (bus 18). The lateral at buses 19–22 has almost none: it leaves the
  main feeder at bus 2, before the error has built up, and carries little power. The −30% run sits
  slightly lower, because its tighter limits hold the flows, and so the losses, down: 99.53 kW at
  interval 39, against 106.25 kW in Base.

![AC losses per interval](../../detection/results/obj2_lindistflow_error/ac_losses_per_interval.png)

- **What it shows.** The real (AC) losses of the whole feeder in each half-hour, in both runs.
  LinDistFlow puts every one of them at zero.
- **What to notice.** The losses follow the load: between 44.4 and 72.7 kW up to interval 30, then
  rising to the evening peak of 106.25 kW at interval 39. The two runs stay close all day and differ
  most in the evening, by up to 7.1 kW at interval 40, where the −30% limits hold the flows down.

![Flow gap per branch at interval 39](../../detection/results/obj2_lindistflow_error/flow_gap_t39.png)

- **What it shows.** For each branch at the evening peak (Base, interval 39), how much more P it carries
  in AC than LinDistFlow says (bars), next to the AC losses of all the branches downstream of it
  (rings). Each branch is drawn at the bus it feeds.
- **What to notice.** Every ring sits on top of its bar: the gap is exactly the downstream losses. It
  is largest at branch 1–2, the substation meter's branch, which carries the whole feeder's 106.25 kW of
  losses, and it shrinks with every step away from the substation. The other four meters see far less:
  14.73 kW on 6–7, 11.98 kW on 6–26, 4.57 kW on 3–23 and 0.56 kW on 2–19.

![AC loading against market loading](../../detection/results/obj2_lindistflow_error/loading_vs_market.png)

- **What it shows.** Each dot is one branch in one interval, zoomed to loadings of 80% and above.
  Across: the branch's loading in the market (its LinDistFlow flow as a share of its limit). Up: its
  loading in AC. Above the dotted diagonal, the real flow is larger than the market's; above the dashed
  line, the branch is over its limit.
- **What to notice.** In Base only one branch reaches its limit in the market, 2–19 at interval 25, and
  in AC it stays just under (0.997). In the −30% run, 26 branch-intervals go over the limit in AC
  (orange), all where the market's loading was between 96.5% and 100%. Almost all the dots sit just
  above the diagonal: the real flows carry the downstream losses as well.

### Discussion

- **Why LinDistFlow is optimistic.** LinDistFlow drops the loss terms from the branch-flow equations.
  Each branch's voltage drop is computed from too small a flow, so every voltage comes out slightly too
  high. The error builds up with distance from the substation, which is why it peaks at bus 18, the far
  end of the main feeder.
- **Why the flow error is largest near the substation.** Losses add up toward the source. A branch near
  the substation carries the losses of everything below it, so the meter on branch 1–2 sees the largest
  gap between the model and reality (the flow-gap figure). This is the mechanism behind the proposal's
  second gap.
- **The schedules can violate limits when flows run close to them.** A forward flow (toward the
  loads) that LinDistFlow puts within a few percent of its limit goes over in AC, because the real flow
  also carries the losses downstream of it. At −30% all 26 hidden violations sit where the market's
  loading was between 96.5% and 100%, and the worst goes over by 3.85% (the loading figure). A reverse
  flow at its limit does not go over, because the losses shrink it on its way back toward the
  substation: this is Base's one branch at its limit (2–19, interval 25, AC loading 0.997). **Gap 1 is
  answered:** the schedules are not always safe in AC, but the violations are small and appear only
  where flows run close to their limits.
- **$\hat{L}$ is a good estimate.** It captures 95.3% of the real losses, which is why the loss-corrected
  operator behaves well in objective 3.

---

## Objective 3: the WLS estimator and its alarm

### Aim

A WLS estimator on the operator's LinDistFlow model, with a chi-square bad-data alarm:
- **consistent data** gives back the schedule exactly, with J = 0;
- **a gross error** on any meter raises the alarm;
- **on an honest day**, J stays below the threshold in all 48 intervals, after calibration if needed.

Reported: the honest J per interval, the baseline's alarms before calibration, and the calibration
values.

### What was built

- **To check it yourself:** from `detection/`, run `run_objective3.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_wls.py` and `test_objective3.py`). The commands are in the root README.
- **The estimator:** `wls.build_estimator`.
- **The calibration:** `wls.calibrate`.
- **The tables:** `run_objective3.tables`.
- **Tests:** `test_wls.py` checks consistent data, gross errors, the H matrix and the σ rules;
  `test_objective3.py` checks the honest day after calibration.
- **Method notes:**
  - **The gross-error check is sized from the threshold.** It uses an error of twice the reading change
    that would sit exactly at the alarm line, not a fixed +10%, which would not trip the lateral meters
    at p = 20%.
  - **Calibration widens every meter,** not only the one that alarmed. Widening only the substation
    meter (baseline, five meters, p = 2%) still leaves 5 false alarms on the honest day.
  - **The honest-day figure shows J before calibration,** so the problem calibration solves is
    visible. `honest_J.csv` has both `J_before` and `J_after`.

### Results

**Terms used here.**
- **σ** is the accuracy the estimator assumes for a measurement. A larger σ means it trusts that
  measurement less, so an error there counts for less.
- **J** measures how badly the readings disagree with the estimator's best fit: each measurement's
  leftover error is divided by its σ, squared, and the results are added up. On an honest day J should
  stay small.
- **The threshold** is the J above which the alarm goes off: 3.84 with the substation meter alone and
  11.07 with five meters. It is set so that random errors alone would cross it 5% of the time
  (α = 0.05). With five meters there are more readings for J to add up, so the threshold is higher.
- **A false alarm** is an alarm on the honest day, when nobody cheats.
- **A combination** is one operator, one meter setup and one value of p: 2 × 2 × 4 = 16 in all, 8 for
  each operator.
- **Calibration** is applied only to a combination with false alarms. Each meter's σ is widened by the
  largest error that meter showed on the honest day, $e_b$, so that the honest day no longer alarms.

**What was found.**
- **The loss-corrected operator never raises a false alarm.** In all 8 of its combinations, J is at
  most 0.044 in any interval, far below both thresholds. It never needs calibration.
- **The baseline operator raises false alarms in 3 of its 8 combinations:**

  | Meters | p | Honest intervals that alarm | Widening $e_b$ |
  |---|---|---|---|
  | substation only | 2% | 48 of 48 | 106.25 kW |
  | substation only | 5% | 23 of 48 | 106.25 kW |
  | five | 2% | 29 of 48 | 1–2: 106.25 kW; 2–19: 1.11 kW; 3–23: 6.04 kW; 6–26: 15.44 kW; 6–7: 15.23 kW |

- **The substation meter's widening, 106.25 kW, is exactly the feeder's peak losses** (interval 39).
  The baseline's error at the substation is the losses it leaves out.
- **The widening is large next to the meters' own σ.** In the five-meter combination at p = 2%, the σ
  of meter 6–26 at interval 7 grows from 4.61 kW to 16.11 kW, about 3.5 times.
- **After calibration,** no honest interval alarms in any combination.

Files are in `detection/results/obj3_estimator/`: `honest_J.csv` (columns `J_before` and `J_after`,
per interval) and `calibration.csv` (columns `needed`, `alarms_before` and `e_kw`, per meter).

![Honest-day J before calibration](../../detection/results/obj3_estimator/honest_J.png)

- **What it shows.** J on the honest day, in each of the 48 intervals, before any calibration. Top row:
  the loss-corrected operator. Bottom row: the baseline. Left: the substation meter alone. Right: five
  meters. Each line is one value of p, from light (2%) to dark (20%), and the dashed line is the
  threshold. The vertical axis is logarithmic: each grid line is ten times the one below.
- **What to notice.** The top row stays far below the threshold all day. In the bottom row the lightest
  lines cross it: these are the false alarms in the table (p = 2% and 5% on the left, p = 2% on the
  right). The darker lines, with looser pseudo-measurements, sit lower.

### Discussion

- **The baseline's false alarms are the losses.** On an honest day nobody cheats, yet the substation
  meter reads more than the baseline expects, by exactly the losses it leaves out. The estimator cannot
  tell this from bad data. An undelivered negawatt would leave the same mark: this is the proposal's
  mechanism, seen on a day when nobody cheats.
- **The operator has two ways out:**
  - **correct for the losses,** as the loss-corrected operator does. Almost no honest error is left;
  - **widen its tolerances** until the losses fit inside them, as the calibrated baseline does. This
    costs sensitivity, as objective 4 shows.
- **Why looser pseudo-measurements avoid the false alarms.** When the operator trusts each user's
  schedule less (a larger p), the estimator can explain the extra meter reading as small errors spread
  over many users' schedules, so J stays under the threshold. The baseline needs no calibration from
  p = 10% with the substation meter alone, and from p = 5% with five meters.

---

## Objective 4: the smallest false claim the estimator detects

### Aim

- **Scenario 1.** For every bus 2–33, at intervals 7 and 39, for both setups, all four accuracies and
  both operators (1,024 cases): the smallest false claim c* that raises the alarm, by scan then
  bisection. Also the closed-form estimate next to it.
- **Scenario 2.** Groups of sellers claiming together at interval 7: the smallest factor f* of their
  real sales that raises the alarm.
- **Scenario 3.** Night against peak, from scenario 1.
- **Outputs:** a detectability map, the scenario-2 table, the operator comparison, and the closed form
  against the full search.

### What was built

- **To check it yourself:** from `detection/`, run `run_objective4.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_claims.py` and `test_objective4.py`). The commands are in the root README.
- **Functions:** `run_objective4.scenario1`, `run_objective4.scenario2` and `run_objective4.scenario3`,
  on top of `claims.smallest_claim_kw`, `claims.closed_form_claim_kw` and
  `claims.smallest_group_factor`.
- **The run** takes 22,820 AC solves in 6.3 s. Over all of them the largest final mismatch is
  $9.98 \times 10^{-9}$ pu, and the largest power-balance error is 0.0002 kW.
- **Tests:** `test_claims.py` checks the search and the agreement of the two methods on linear data;
  `test_objective4.py` checks the scenario tables and the self-check.
- **Method notes:**
  - **7 group tests, not 8.** Zone 23–25, behind meter 3–23, has no seller at interval 7.
  - **The operator-comparison figure is drawn at p = 2% only.** At p = 5% the baseline's lower
    thresholds come from its near-false-alarm state (see the discussion), and a figure at that accuracy
    would mislead. All accuracies are in the CSV.
  - **Calibration state in every row.** Each result row records whether its setup was calibrated, and
    the honest J at that interval.

### Results

**Terms used here.**
- **A false claim of c kW** at a bus: the user sold c kW of negawatts but did not reduce its load, so its
  real load is c kW above its schedule. The operator still expects the schedule.
- **c\*** is the smallest false claim at a bus that raises the alarm. Anything smaller stays hidden, so
  a higher c* means a claim is easier to hide.
- **Caught** means c* is no larger than what the user really sold: a user that delivered none of its
  sale would raise the alarm. **Hidden** means it could deliver nothing without an alarm.
- **f\*** is the same idea for a group. Every member claims f times its real sale, and f* is the
  smallest f that raises the alarm. With f* ≤ 1 the group cannot deliver nothing unnoticed; with
  f* > 1 it can.
- **Approach A** finds c* with the full AC power flow. **Approach B** estimates it with a closed formula
  from the linear model, as a cross-check on A.
- **Calibrated** means the baseline operator's meter σ were widened in objective 3. That happened in
  three settings: the substation meter alone at p = 2% and 5%, and five meters at p = 2%.

**Scenario 1: one false claim at a time.** The search ran 1,024 times: 32 buses × 2 intervals × 2 meter
setups × 4 values of p × 2 operators.

- **Almost nothing is caught.** The thresholds range from 7.5 kW to 299.3 kW, while the largest real
  negawatt sale in these intervals is 9.58 kW. There are 320 cases where the bus really sold: 20 sales
  (19 at night, 1 at the peak), each under 16 settings. Only 6 are caught, and all six share one
  setting:
  - buses 19, 21 and 22, on the lateral behind meter 2–19;
  - interval 7, at night;
  - five meters, with p = 2%;
  - either operator (three each).
- **Where on the feeder.** For one setting, the loss-corrected operator at night (interval 7) with
  p = 2%:

  | Buses | c*, substation meter alone | c*, five meters |
  |---|---|---|
  | 2–6, the main feeder near the substation | 39.0–40.4 kW | 64.8–67.2 kW |
  | 7–18, the main feeder behind meter 6–7 | 37.7–38.9 kW | 22.7–23.4 kW |
  | 19–22, the lateral behind meter 2–19 | 40.3–40.4 kW | 7.5 kW |
  | 23–25, the lateral behind meter 3–23 | 39.5–39.8 kW | 26.2–26.4 kW |
  | 26–33, the lateral behind meter 6–26 | 38.2–38.9 kW | 20.0–20.3 kW |

  With the substation meter alone, location barely matters. With five meters it matters a lot: buses
  2–6, which only the substation meter sees, become the hardest to catch, and the 19–22 lateral the
  easiest.
- **Which buses are hardest to catch with five meters depends on p:**

  | p | Loss-corrected operator | Baseline operator |
  |---|---|---|
  | 2% | buses 2–6 | buses 2–6 |
  | 5% | buses 2–6 | buses 23–25 |
  | 10% | buses 23–25 | buses 23–25 |
  | 20% | buses 23–25 | buses 23–25 |

  The table is the same at night and at the peak.
- **The calibrated baseline is nearly blind.** With the substation meter alone at p = 2%, calibration
  widened its meter by the full feeder losses. Its thresholds at night are 144.9–156.8 kW, against
  37.7–40.4 kW for the loss-corrected operator.
- **Approach B against approach A.** B lies above A by a median of 3.7% and at most 13.1%, measured as
  (B − A) / A, and is never more than 0.1% below it. So B is conservative.

**Scenario 2: groups claiming together** (interval 7). For one setting, the loss-corrected operator
with p = 2%:

| Group | Buses | Real sales (kW) | f*, substation meter alone | f*, five meters |
|---|---|---|---|---|
| pair on one lateral | 21, 22 | 18.2 | 2.21 | 0.41 |
| pair across the feeder | 18, 22 | 18.2 | 2.15 | 0.74 |
| zone 2–6 | 3, 5, 6 | 23.0 | 1.72 | 2.86 |
| zone 19–22 | 19, 21, 22 | 27.8 | 1.45 | 0.27 |
| zone 7–18 | 9–13, 15–18 | 60.8 | 0.63 | 0.38 |
| zone 26–33 | 26, 27, 28, 33 | 25.5 | 1.51 | 0.79 |
| all sellers | all 19 | 137.1 | 0.28 | 0.20 |

- **Five meters help every group except zone 2–6,** whose f* rises from 1.72 to 2.86: the same effect
  as for single claims at buses 2–6.
- **Over every setting,** 7 groups × 2 operators × 2 meter setups × 4 values of p, there are 112
  results. In 32 of them f* is at most 1: the group would be caught before it failed to deliver
  everything it sold.
- **Zone 2–6 is never caught.** Its smallest f* over all 16 settings is 1.20, and once it is above 10.
  Buses 3, 5 and 6 could all deliver nothing without an alarm, in every setting.

<details>
<summary>The full scenario-2 table: every group, operator, meter setup and p</summary>

Each cell gives f* and, in brackets, the total false claim at that f*.

| Group | Buses | nW sold (kW) | Operator | Setup | p = 2% | p = 5% | p = 10% | p = 20% |
|---|---|---|---|---|---|---|---|---|
| pair_same_lateral | 21 22 | 18.2 | LinDistFlow + L̂ | 1 meter (substation) | 2.21 (40.3 kW) | 3.11 (56.6 kW) | 5.20 (94.6 kW) | 9.85 (179.3 kW) |
| pair_same_lateral | 21 22 | 18.2 | LinDistFlow only | 1 meter (substation) | 8.58 (156.1 kW) | 8.79 (159.9 kW) | 2.29 (41.7 kW) | 6.96 (126.7 kW) |
| pair_same_lateral | 21 22 | 18.2 | LinDistFlow + L̂ | 5 meters | 0.41 (7.5 kW) | 0.83 (15.1 kW) | 1.59 (29.0 kW) | 3.15 (57.3 kW) |
| pair_same_lateral | 21 22 | 18.2 | LinDistFlow only | 5 meters | 0.43 (7.9 kW) | 0.62 (11.3 kW) | 1.35 (24.5 kW) | 2.89 (52.6 kW) |
| pair_across | 22 18 | 18.2 | LinDistFlow + L̂ | 1 meter (substation) | 2.15 (39.0 kW) | 3.01 (54.9 kW) | 5.03 (91.6 kW) | 9.54 (173.5 kW) |
| pair_across | 22 18 | 18.2 | LinDistFlow only | 1 meter (substation) | 8.30 (151.1 kW) | 8.51 (154.8 kW) | 2.22 (40.4 kW) | 6.74 (122.7 kW) |
| pair_across | 22 18 | 18.2 | LinDistFlow + L̂ | 5 meters | 0.74 (13.5 kW) | 1.48 (26.9 kW) | 2.82 (51.3 kW) | 5.57 (101.4 kW) |
| pair_across | 22 18 | 18.2 | LinDistFlow only | 5 meters | 0.80 (14.6 kW) | 1.00 (18.3 kW) | 2.26 (41.2 kW) | 4.97 (90.4 kW) |
| zone_2_6 | 3 5 6 | 23.0 | LinDistFlow + L̂ | 1 meter (substation) | 1.72 (39.6 kW) | 2.42 (55.6 kW) | 4.04 (92.9 kW) | 7.67 (176.3 kW) |
| zone_2_6 | 3 5 6 | 23.0 | LinDistFlow only | 1 meter (substation) | 6.67 (153.4 kW) | 6.84 (157.2 kW) | 1.78 (40.9 kW) | 5.42 (124.5 kW) |
| zone_2_6 | 3 5 6 | 23.0 | LinDistFlow + L̂ | 5 meters | 2.86 (65.8 kW) | 3.06 (70.3 kW) | 3.37 (77.3 kW) | 4.29 (98.7 kW) |
| zone_2_6 | 3 5 6 | 23.0 | LinDistFlow only | 5 meters | > 10 | 1.20 (27.6 kW) | 1.68 (38.7 kW) | 2.68 (61.5 kW) |
| zone_19_22 | 19 21 22 | 27.8 | LinDistFlow + L̂ | 1 meter (substation) | 1.45 (40.3 kW) | 2.04 (56.7 kW) | 3.41 (94.7 kW) | 6.47 (179.7 kW) |
| zone_19_22 | 19 21 22 | 27.8 | LinDistFlow only | 1 meter (substation) | 5.63 (156.4 kW) | 5.77 (160.3 kW) | 1.50 (41.7 kW) | 4.57 (126.9 kW) |
| zone_19_22 | 19 21 22 | 27.8 | LinDistFlow + L̂ | 5 meters | 0.27 (7.5 kW) | 0.54 (15.1 kW) | 1.04 (29.0 kW) | 2.07 (57.4 kW) |
| zone_19_22 | 19 21 22 | 27.8 | LinDistFlow only | 5 meters | 0.28 (7.9 kW) | 0.41 (11.3 kW) | 0.88 (24.5 kW) | 1.90 (52.6 kW) |
| zone_7_18 | 9 10 11 12 13 15 16 17 18 | 60.8 | LinDistFlow + L̂ | 1 meter (substation) | 0.63 (38.0 kW) | 0.88 (53.4 kW) | 1.47 (89.2 kW) | 2.77 (168.6 kW) |
| zone_7_18 | 9 10 11 12 13 15 16 17 18 | 60.8 | LinDistFlow only | 1 meter (substation) | 2.42 (146.9 kW) | 2.48 (150.5 kW) | 0.65 (39.3 kW) | 1.96 (119.4 kW) |
| zone_7_18 | 9 10 11 12 13 15 16 17 18 | 60.8 | LinDistFlow + L̂ | 5 meters | 0.38 (22.9 kW) | 0.62 (37.9 kW) | 1.13 (68.6 kW) | 2.19 (133.3 kW) |
| zone_7_18 | 9 10 11 12 13 15 16 17 18 | 60.8 | LinDistFlow only | 5 meters | 0.76 (46.1 kW) | 0.36 (21.8 kW) | 0.83 (50.5 kW) | 1.87 (113.7 kW) |
| zone_26_33 | 26 27 28 33 | 25.5 | LinDistFlow + L̂ | 1 meter (substation) | 1.51 (38.7 kW) | 2.13 (54.3 kW) | 3.55 (90.7 kW) | 6.73 (172.0 kW) |
| zone_26_33 | 26 27 28 33 | 25.5 | LinDistFlow only | 1 meter (substation) | 5.86 (149.7 kW) | 6.01 (153.4 kW) | 1.57 (40.0 kW) | 4.76 (121.6 kW) |
| zone_26_33 | 26 27 28 33 | 25.5 | LinDistFlow + L̂ | 5 meters | 0.79 (20.2 kW) | 1.47 (37.4 kW) | 2.76 (70.4 kW) | 5.43 (138.6 kW) |
| zone_26_33 | 26 27 28 33 | 25.5 | LinDistFlow only | 5 meters | 1.74 (44.4 kW) | 0.81 (20.8 kW) | 2.00 (51.0 kW) | 4.58 (117.0 kW) |
| all_sellers | 3 5 6 9 10 11 12 13 15 16 17 18 19 21 22 26 27 28 33 | 137.1 | LinDistFlow + L̂ | 1 meter (substation) | 0.28 (38.9 kW) | 0.40 (54.6 kW) | 0.67 (91.3 kW) | 1.26 (173.0 kW) |
| all_sellers | 3 5 6 9 10 11 12 13 15 16 17 18 19 21 22 26 27 28 33 | 137.1 | LinDistFlow only | 1 meter (substation) | 1.10 (150.6 kW) | 1.13 (154.3 kW) | 0.29 (40.2 kW) | 0.89 (122.3 kW) |
| all_sellers | 3 5 6 9 10 11 12 13 15 16 17 18 19 21 22 26 27 28 33 | 137.1 | LinDistFlow + L̂ | 5 meters | 0.20 (27.8 kW) | 0.38 (52.2 kW) | 0.70 (96.3 kW) | 1.33 (183.0 kW) |
| all_sellers | 3 5 6 9 10 11 12 13 15 16 17 18 19 21 22 26 27 28 33 | 137.1 | LinDistFlow only | 5 meters | 0.25 (34.2 kW) | 0.20 (27.7 kW) | 0.46 (63.6 kW) | 1.01 (138.9 kW) |

</details>

**Scenario 3: night against peak.** Is a false claim easier to hide at the evening peak (interval 39)
than at night (interval 7)? This compares c* at the same bus, under the same setting.
- **For the loss-corrected operator, always:** c* is higher at the peak in 100% of cases. Loads are
  larger at the peak, so the σ of the pseudo-measurements and of the meters are larger too, and a claim
  has more room to hide.
- **For the baseline operator, only in 32% of cases.** The losses it ignores are largest at the peak, so
  its honest J is already higher there, and a smaller claim tips it over the threshold. With five meters
  at p = 5%, for example, its honest J is 8.59 at the peak against 4.41 at night, with a threshold of
  11.07.
- **Over both operators,** c* is higher at the peak in 66% of cases.

Files are in `detection/results/obj4_detectability/`:
- `scenario1_thresholds.csv`: columns `c_star_kw` (approach A), `c_closed_form_kw` (approach B),
  `nw_sold_kw`, `status`, `calibrated` and `j_honest`;
- `scenario2_groups.csv` and `scenario2_table.md`;
- `scenario3_night_vs_peak.csv`;
- `run_info.csv`.

![Detectability map, loss-corrected operator](../../detection/results/obj4_detectability/detectability_map.png)

- **What it shows.** c* at every bus, for the loss-corrected operator. Top row: the substation meter
  alone. Bottom row: five meters. Left: night (interval 7). Right: the evening peak (interval 39). Each
  line is one value of p, from light (2%) to dark (20%). The black dashes are the negawatts each bus
  really sold; a bus with no dash sold nothing. The vertical axis is logarithmic.
- **What to notice.** Almost every line lies far above the dashes: a user could claim several times its
  real sale without an alarm. The one exception is the lightest line at buses 19–22, at night with five
  meters, which dips below the dashes at buses 19, 21 and 22: three of the six catches. With the
  substation meter alone the lines are flat along the feeder. With five meters the light lines are
  highest at buses 2–6 and lowest at buses 19–22.

![Operator comparison at p = 2%](../../detection/results/obj4_detectability/operator_comparison.png)

- **What it shows.** c* at every bus for both operators at p = 2%: blue with the loss estimate, orange
  without it (the baseline). The panels are laid out as in the map above. Each panel's title gives the
  loss-corrected operator's honest J and notes that the baseline was calibrated.
- **What to notice.** The orange line is above the blue one at 121 of the 128 points: the calibrated
  baseline needs a much larger claim before it alarms, up to 299.3 kW at buses 2–6. The 7 exceptions
  are buses 19–25 at the peak with five meters, where the two lines are close.

### Discussion

- **A false claim of a real sale is almost always hidden.** Real sales are at most 9.58 kW. The
  smallest claim that raises the alarm anywhere is 7.5 kW, and only on one lateral, with five meters
  and very accurate pseudo-measurements. A user can usually claim several times what it sold before
  the estimator notices.
- **Why lateral 19–22 is the exception.** Meter 2–19 sees only four buses and carries a small flow.
  Its σ, 1% of its reading, is only 1.46 kW at night. The other meters' σ are larger: 4.97 kW (3–23),
  4.69 kW (6–26), 6.13 kW (6–7) and 19.87 kW (the substation meter). So a claim behind 2–19 is a large
  share of what its meter reads. On the main feeder, the same claim is a small change in a large flow,
  measured with a larger σ.
- **Leaving out $\hat{L}$ does not make detection better.** In one setting the baseline looks more
  sensitive: five meters at p = 5%, where its thresholds are lower than the loss-corrected operator's at
  every bus, in both intervals. This is not real sensitivity. Because of the losses it ignores, its
  honest J already sits near the threshold of 11.07: 4.41 at night and 8.59 at the peak, against 0.01
  and 0.03 for the loss-corrected operator. A claim only has to add the rest. An operator that close
  to false alarms is not usable, and where it had to be calibrated it is nearly blind: 144.9–156.8 kW
  with the substation meter alone at p = 2%.
- **More meters can be worse, for buses 2–6.** Five meters should catch more than one, and for most
  buses they do. For claims at buses 2–6 they do worse in 7 of 16 cases, where a case is one operator,
  one value of p and one interval:
  - the loss-corrected operator at p = 2% and 5%, in both intervals (4 cases);
  - the baseline at p = 2%, in both intervals (2 cases);
  - the baseline at p = 10%, in one interval (1 case).

  Two effects combine. A claim at buses 2–6 shows only on the substation meter, which has the largest
  σ: 19.87 kW at night. And with five meters the threshold rises from 3.84 to 11.07. When the
  pseudo-measurements are tight, the substation meter's σ alone sets c*: about √3.84 × 19.87 = 39.0 kW
  with one meter, and √11.07 × 19.87 = 66.1 kW with five. That is close to the 39.0–40.4 kW and
  64.8–67.2 kW found. When the pseudo-measurements are loose, the opposite holds. With one meter, the
  estimator can spread a claim over all 32 users' schedules. With five, the other four meters vouch for
  their own parts of the feeder and leave only buses 2–6 to absorb it, so five meters do better.
- **The closed form is a safe shortcut.** It is never more than 0.1% below the full search, and it
  overestimates by a median of 3.7%. The gap is the nonlinearity: a real claim also raises the losses
  upstream of it, which the linear model leaves out, so the meters move a little more than the closed
  form expects and the AC search alarms sooner.

---

## The two gaps, answered

- **Gap 1: are the cleared schedules safe in AC?** Mostly, but not always. LinDistFlow is optimistic
  about voltage by at most 0.0016 pu, and no voltage limit is broken in AC. The branch flows are short
  by exactly the downstream losses, which add up to 1,617.6 kWh of energy over the Base day. When flows
  run close to their limits, as at −30%, this hides 26 violations of up to 3.85%.
- **Gap 2: can the operator verify a negawatt delivery from feeder meters?** No, not with the meters
  studied. Even in the best case, with no meter noise, only 6 of 320 false claims of a real sale are
  caught, all on one lateral and only with five meters and 2% pseudo-measurements. The missing losses
  are part of the reason: they push the baseline into false alarms, and the calibration that silences
  them blinds it. But even the loss-corrected operator, which has almost no model error, cannot see
  claims this small through a few feeder meters.

**The proposal's prediction, that false claims hide most easily near the substation, held in part.**
- **With the substation meter alone, it does not hold.** The thresholds are almost flat along the
  feeder: 40.4 kW at bus 2 against 37.7 kW at bus 18 (loss-corrected, p = 2%, interval 7). Bus 2 is
  only slightly harder to catch.
- **With five meters and tight pseudo-measurements, it holds.** For the loss-corrected operator at
  p = 2% and 5%, and for the baseline at p = 2%, buses 2–6 have the highest thresholds on the feeder, and
  zone 2–6 is never caught, even when it delivers nothing (smallest f* over all setups 1.20). From
  p = 10% upward the ranking reverses: buses 23–25 are always harder to catch than buses 2–6.
- **But the cause is not the one the proposal gave.** It is coverage and the substation meter's σ.
  Buses 2–6 are seen only by the substation meter, whose σ (1% of the whole feeder's flow, 19.87 kW at
  interval 7) is the largest of any meter, and with five meters the alarm threshold is 11.07 instead
  of 3.84. The losses do accumulate toward the substation (objective 2), but what decides
  detectability near the substation is which meters see the bus and how accurate they are.

## What the results suggest next

Only what the data supports:
- **Every catch needed five meters and p = 2%**, so meter placement and accurate per-user forecasts
  matter more than anything else studied.
- **The 2–19 lateral was the only place claims were caught.** Meters 3–23 and 6–26 also sit at the
  head of a lateral, yet their thresholds are 26.2–26.4 kW and 20.0–20.3 kW (loss-corrected, p = 2%,
  interval 7). What set 2–19 apart is its small flow, and so its small σ.
- **The thresholds are a best case.** Meter noise was not modelled; it is expected to raise them, but
  this was not tested.
- **Verification needs another source of data,** such as per-user smart-meter data after the fact. This
  follows from how far the thresholds lie above real sales, but this study did not test it.

## Assumptions and limits

- **Every threshold is a deterministic best case for the operator.** The meters have no noise, and
  honest users follow their schedules exactly.
- **Limit checks use the sending end of each branch only.** The receiving end carries slightly less
  power, so this is the stricter end for flows in the normal direction.
- **The two models disagree on direction twice.** LinDistFlow and AC disagree on the direction of P on
  branch 6–26 at intervals 28 and 31, in both runs, where the flow is close to zero and reverses.
  Elsewhere the directions agree.
- **Meter σ has no lower bound.** A meter whose predicted reading were zero would get σ = 0. This does
  not happen at intervals 7 and 39.
- **The figures' log axes start at 0.5 kW.** Thresholds below it would be cut off, but the smallest is
  7.5 kW.
- **The CES injections are treated as known exactly.** The pseudo-measurement σ covers only each user's
  own net load, so a battery's charging or discharging carries no uncertainty.
- **The meters read P only,** with no voltage or Q measurement.
- **Each meter's σ is set from its predicted reading,** so the weights stay fixed as the claim grows.
- **Three code-level gaps are known and remain.** The branch order that
  `lindistflow.lindistflow` relies on (each branch's from-bus solved first) is not checked by
  `network.make_network`; the claim search's cache hands back its own stored array; and two outputs
  have no test: no test case produces the "caught" label, and `scenario2_markdown` has no test. None of
  them changes the committed results.

## Reproducing the numbers

The results are committed. To recompute them, follow [`README.md`](../../README.md).
Each runner rewrites its own folder under `detection/results/`.

## References

[7] J. Yang, K. Wang, F. Luo, and F. Wen, "AC network-constrained peer-to-peer electricity market model
in low-voltage power distribution networks," *Int. J. Elect. Power Energy Syst.*, vol. 154, 2023.

[8] A. Primadianto and C.-N. Lu, "A review on distribution system state estimation," *IEEE Trans.
Power Syst.*, vol. 32, no. 5, 2017.