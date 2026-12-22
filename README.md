# Verifying Peer-to-Peer Negawatt Trades with AC Power Flow and State Estimation

How Large a False Claim Can Hide on a Distribution Feeder?

EE520 term paper, King Fahd University of Petroleum and Minerals (KFUPM).
Authors: Ezzeldin Ismail and Rasheed Oyewole. Instructor: Dr. Abdulaziz Al-Qwbaiban.

This repository holds the code and saved results behind the paper (submitted separately).

## What this is

32 users on the IEEE 33-bus distribution feeder trade energy in a peer-to-peer market and share four
cloud energy storage units. They trade kilowatts and negawatts, where a negawatt is a promised
reduction in a user's own consumption. No meter reads a reduction, so the operator can check it only
through its effect on the feeder. The market clears on a linear network model, LinDistFlow, which
leaves out losses, and the operator sees only a few meters.

The paper asks how large a false negawatt claim the operator can rule out from the cleared schedule
and a few feeder meters. Its three research questions are:

| | Question | Paper section | Run |
|---|---|---|---|
| RQ1 | How wrong is the clearing model against the AC truth? | III, V-A, V-B | `run_objective1.py`, `run_objective2.py` |
| RQ2 | Does the loss correction keep the verifier silent on honest days? | IV, V-C | `run_objective3.py` |
| RQ3 | What is the smallest detected claim c* for each seller, meter placement and schedule accuracy, and how does it compare with real sales? | IV-D to IV-F, V-D, V-E | `run_objective4.py` |

The scripts are named `run_objective1` to `run_objective4`, from the project's original plan.
Objectives 1 and 2 answer RQ1, objective 3 answers RQ2 and objective 4 answers RQ3.

The code uses numpy and scipy only. No power-system library is used. MATPOWER appears only as a
saved reference run.

**The market is not part of this repository.** The paper takes the cleared schedules of the authors'
earlier kW/nW market with cloud energy storage (paper refs. [12], [13]) as given. Only its saved
schedules and input data are included (`market_model/`, data files only). The code reads them and never
re-solves the market.

## Folders

| Folder | Content |
|---|---|
| `detection/` | Python code, tests and results |
| `matpower/` | The IEEE 33-bus case (`case33bw.m`) and the saved MATPOWER reference run |
| `market_model/` | The market's saved inputs and cleared schedules (data files only) |

## Requirements

- Python 3 with `venv` and `pip`. The code was tested with Python 3.13 on Windows.
- Internet access once, to install numpy, scipy, pandas, matplotlib and pytest from `detection/requirements.txt`.
- About 200 MB of disk space and a few minutes. No MATPOWER, Julia or GPU is needed.

## Get the code

Download the repository as a ZIP from GitHub and unzip it, or clone it:

```
git clone https://github.com/OyewoleRasheed/EE520-Negawatt-Verification.git
cd EE520-Negawatt-Verification
```

The repository is private: sign in to GitHub with an account that has been given access.

## Setup (once per machine)

All commands start from the repository root (the folder that contains this README).

Windows PowerShell:

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r detection\requirements.txt
```

Use PowerShell, not `cmd`. If `python` is not found, try `py -m venv .venv`.

Mac or Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r detection/requirements.txt
```

## Run

Run everything from the `detection` folder. Windows PowerShell:

```
cd detection
$env:PYTHONUTF8="1"
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe run_objective1.py
..\.venv\Scripts\python.exe run_objective2.py
..\.venv\Scripts\python.exe run_objective3.py
..\.venv\Scripts\python.exe run_objective4.py
..\.venv\Scripts\python.exe guide_figures.py
```

Mac or Linux (replace `..\.venv\Scripts\python.exe` with `../.venv/bin/python`):

```
cd detection
export PYTHONUTF8=1
../.venv/bin/python -m pytest -q
../.venv/bin/python run_objective1.py
../.venv/bin/python run_objective2.py
../.venv/bin/python run_objective3.py
../.venv/bin/python run_objective4.py
../.venv/bin/python guide_figures.py
```

| Command | What it does | What you should see |
|---|---|---|
| `pytest -q` | all tests | `55 passed` (10–20 s) |
| `run_objective1.py` | NR solver against the MATPOWER report | `total_loss_kw` 202.677, `min_vm` 0.9131 at bus 18, 3 iterations |
| `run_objective2.py` | LinDistFlow error on Base and −30% | `day_ac_loss_kwh` 1617.6, `n_hidden_violations` 0 and 26, `worst_overshoot_pct` 3.85 |
| `run_objective3.py` | estimator on the honest day | `max honest J, loss-corrected` 0.044 |
| `run_objective4.py` | smallest detected false claim | `n_thresholds` 1024, `n_ac_solves` 22820, `max_mismatch_pu` about 1e-8 (about 30 s) |
| `guide_figures.py` | three more figures | prints nothing; the PNGs appear under `detection/results/` |

Run the objectives in order, because `guide_figures.py` reads the CSVs that objectives 1 and 2 write.
Re-running rewrites the files in `detection/results/`. The numbers stay the same; the figure files and
the run time in `run_info.csv` may differ slightly.

`PYTHONUTF8` is needed on Windows because some result files contain non-ASCII characters. Without it,
`run_objective4.py` can stop with a `UnicodeEncodeError`.

**Troubleshooting**
- `ModuleNotFoundError`: the packages were not installed into `.venv`. Repeat the install command, and
  call Python as `..\.venv\Scripts\python.exe` (or `../.venv/bin/python`), not plain `python`.
- `FileNotFoundError` for a data file: run the scripts from inside the `detection` folder.
- `UnicodeEncodeError`: set `PYTHONUTF8` as above and run the command again.

## Where each number in the paper comes from

Saved copies of all results are included, so they can be read without running anything. Each runner
writes into its own folder under `detection/results/`.

| Paper | Result | File |
|---|---|---|
| Sec. V-A | NR loss 202.677 kW, 3 iterations, minimum voltage 0.9131 pu at bus 18 | `obj1_validation/summary.csv` |
| Table I, Fig. 3 | LinDistFlow error on Base and −30%: voltage, losses, 26 hidden violations | `obj2_lindistflow_error/summary.csv`, `losses.csv`, `hidden_violations.csv`, `ac_losses_per_interval.png` |
| Sec. V-C | Honest-day J of the loss-corrected verifier, at most 0.044 | `obj3_estimator/honest_J.csv` |
| Table II, Fig. 4 | Smallest detected claim c* by bus, setup and p | `obj4_detectability/scenario1_thresholds.csv`, `detectability_map.png` |
| Sec. V-D, night versus peak | Interval 7 against interval 39 | `obj4_detectability/scenario3_night_vs_peak.csv` |

The paper reports the **loss-corrected** verifier. The threshold files also hold the baseline operator
(LinDistFlow without the loss correction), so `scenario1_thresholds.csv` has 1,024 rows and the paper's
512 thresholds are its loss-corrected half. See the baseline-operator section at the end of this file.

The paper's headline results, all reproduced by the runs above:

- **RQ1.** LinDistFlow overestimates the voltage at all 1,536 bus-intervals, by at most 1.57 × 10⁻³ pu.
  It misses 1,617.6 kWh of losses over the Base day, and the loss estimate recovers 1,541.0 kWh (95.3%).
  With active-power limits at 70%, 26 branch overloads are hidden, by up to 3.85%.
- **RQ2.** With the loss correction, the honest-day value of J stays below 0.05 in every interval. Without
  it, the substation meter at p = 2% would alarm in all 48 honest intervals.
- **RQ3.** Detection thresholds range from 7.47 to 290.3 kW, against real sales of 4.3 to 9.58 kW. Only 3 of
  the 160 real-sale claims are caught: buses 19, 21 and 22, at interval 7, with five meters and p = 2%.

---

# Detailed results

The sections below go through the results one study part at a time, with the file each number comes from.
The schedules come from the
authors' earlier kW/nW market (paper refs. [12], [13]); its saved outputs are in [`market_model/`](market_model/).

## How to read the numbers

- **The verifier in the paper** is the loss-corrected operator: it uses LinDistFlow plus its own loss
  estimate $\hat{L}$ (paper Eq. (7)) as the expected meter readings. The code also runs a baseline
  operator without $\hat{L}$. Its results are in the last section.
- **Two meter setups:**
  - the substation meter, on branch 1–2 alone (alarm threshold 3.84);
  - five meters, on branches 1–2, 2–19, 3–23, 6–26 and 6–7 (alarm threshold 11.07).
- **p is the accuracy of the pseudo-measurements**, the operator's per-user schedule: 2%, 5%, 10% or
  20% of each user's reference demand. Meters are accurate to 1% of their expected reading.
- **Two study intervals:**
  - interval 7 (03:00, night) has 19 sellers of negawatts who sell 137.1 kW in total;
  - interval 39 (19:00, the evening peak) has a single seller, at bus 11, who sells 7.75 kW.
- **Best case for the operator.** Every detection threshold is a deterministic best case: the meter
  readings are exact AC values with no noise, and honest users follow their schedules exactly. Noise is
  expected to make false claims easier to hide, but this study did not test it.

---
## Objective 1: Newton–Raphson, validated against MATPOWER (paper Sec. III and V-A)

### Aim

A Newton–Raphson AC power flow, matching a MATPOWER run of the same case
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
  below), and `pytest -q` for the tests (`test_acpf.py` and `test_objective1.py`). The commands are in the Run section above.
- **The solver:** `acpf.solve_acpf`,, with its analytic Jacobian.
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

![Our Newton–Raphson against the MATPOWER report](detection/results/obj1_validation/nr_vs_matpower.png)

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
plays the real feeder: its sending-end flows are what the meters read in objectives 2–4. The match
indicates that the errors reported later come from the LinDistFlow model, not from the solver.

---

---

## Objective 2: LinDistFlow error on the market's schedules (paper Sec. V-B, Table I, RQ1)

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
  below), and `pytest -q` for the tests (`test_lindistflow.py` and `test_objective2.py`). The commands are in the Run section above.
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
  - The −30% run has 26 hidden violations, all on P limits: 9 on the substation branch 1–2, at intervals
    36–44 of the evening peak, by up to 3.85%; 12 on branch 3–23 and 5 on branch 23–24, each by less than
    0.9%. The worst is 3.85% above its limit (`hidden_violations.csv`, column `overshoot_pct`). All 26 occur where the
    market loaded the branch to between 96.5% and 100% of its limit (`utilization.csv`, columns
    `market_util` and `ac_util`).
  - In Base one branch sits exactly at its limit: 2–19 at interval 25, carrying a reverse flow back
    toward bus 2. In AC its loading is 0.997, just under the limit.

Files are in `detection/results/obj2_lindistflow_error/`: `summary.csv`, `voltage_error.csv`,
`flow_error.csv`, `losses.csv`, `hidden_violations.csv`, `utilization.csv` and the four figures below.

![LinDistFlow voltage error at interval 39](detection/results/obj2_lindistflow_error/voltage_error_t39.png)

- **What it shows.** How much higher LinDistFlow puts each bus voltage than the AC power flow does, at
  the evening peak (interval 39), in both runs. The line breaks where a lateral starts.
- **What to notice.** The error is zero at the substation and grows along each line, to 0.00156 pu at
  the far end of the main feeder (bus 18). The lateral at buses 19–22 has almost none: it leaves the
  main feeder at bus 2, before the error has built up, and carries little power. The −30% run sits
  slightly lower, because its tighter limits hold the flows, and so the losses, down: 99.53 kW at
  interval 39, against 106.25 kW in Base.

![AC losses per interval](detection/results/obj2_lindistflow_error/ac_losses_per_interval.png)

- **What it shows.** The real (AC) losses of the whole feeder in each half-hour, in both runs.
  LinDistFlow puts every one of them at zero.
- **What to notice.** The losses follow the load: between 44.4 and 72.7 kW up to interval 30, then
  rising to the evening peak of 106.25 kW at interval 39. The two runs stay close all day and differ
  most in the evening, by up to 7.1 kW at interval 40, where the −30% limits hold the flows down.

![Flow gap per branch at interval 39](detection/results/obj2_lindistflow_error/flow_gap_t39.png)

- **What it shows.** For each branch at the evening peak (Base, interval 39), how much more P it carries
  in AC than LinDistFlow says (bars), next to the AC losses of all the branches downstream of it
  (rings). Each branch is drawn at the bus it feeds.
- **What to notice.** Every ring sits on top of its bar: the gap is exactly the downstream losses. It
  is largest at branch 1–2, the substation meter's branch, which carries the whole feeder's 106.25 kW of
  losses, and it shrinks with every step away from the substation. The other four meters see far less:
  14.73 kW on 6–7, 11.98 kW on 6–26, 4.57 kW on 3–23 and 0.56 kW on 2–19.

![AC loading against market loading](detection/results/obj2_lindistflow_error/loading_vs_market.png)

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
  gap between the model and reality (the flow-gap figure).
- **The schedules can violate limits when flows run close to them.** A forward flow (toward the
  loads) that LinDistFlow puts within a few percent of its limit goes over in AC, because the real flow
  also carries the losses downstream of it. At −30% all 26 hidden violations sit where the market's
  loading was between 96.5% and 100%, and the worst goes over by 3.85% (the loading figure). A reverse
  flow at its limit does not go over, because the losses shrink it on its way back toward the
  substation: this is Base's one branch at its limit (2–19, interval 25, AC loading 0.997). **RQ1 is
  answered:** the schedules are not always safe in AC, but the violations are small and appear only
  where flows run close to their limits.
- **$\hat{L}$ is a good estimate.** It captures 95.3% of the real losses, which is why the loss-corrected
  operator behaves well in objective 3.

---

---

## Objective 3: the WLS estimator and its alarm (paper Sec. IV-A to IV-C, V-C, RQ2)

### Aim

A WLS estimator on the operator's LinDistFlow model, with a chi-square bad-data alarm:
- **consistent data** gives back the schedule exactly, with J = 0;
- **a gross error** on any meter raises the alarm;
- **on an honest day**, with the loss correction, J stays below the threshold in all 48 intervals.

Paper Proposition 1 says that J equals the squared size of the meter mismatch, scaled by its expected
uncertainty (paper Eqs. (12)–(13)).

### What was built

- **To check it yourself:** from `detection/`, run `run_objective3.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_wls.py` and `test_objective3.py`). The commands are in the Run section above.
- **The estimator:** `wls.build_estimator`.
- **The tables:** `run_objective3.tables`.
- **Tests:** `test_wls.py` checks consistent data, gross errors, the H matrix and the σ rules;
  `test_objective3.py` checks the honest day.
- **Method note, the gross-error check is sized from the threshold.** It uses an error of twice the
  reading change that would sit exactly at the alarm line, not a fixed +10%, which would not trip the
  lateral meters at p = 20%.

### Results

**Terms used here.**
- **σ** is the accuracy the estimator assumes for a measurement. A larger σ means it trusts that
  measurement less.
- **J** is the value of the WLS objective function: each measurement's leftover error is divided by its σ,
  squared, and the results are added up. On an honest day J should stay small.
- **The threshold** is the J above which the alarm goes off: 3.84 with the substation meter alone and
  11.07 with five meters. It is set so that random errors alone would cross it 5% of the time
  (α = 0.05).
- **A false alarm** is an alarm on the honest day, when nobody cheats.

**What was found (loss-corrected verifier).**
- **No false alarm.** The honest-day J is below 0.05 in every interval and setup: 0.01 at interval 7 and
  0.04 at interval 39 (the largest over all intervals is 0.044). That is at least 75 times below the
  thresholds 3.84 and 11.07.
- **Without the loss correction, the substation meter at p = 2% would alarm in all 48 honest intervals,**
  because it reads 44–106 kW of losses that the schedule leaves out (`honest_J.csv`, baseline rows).

The honest readings are the AC solution of the scheduled demands, so an honest day here contains model
error but no forecast error. The false-alarm result does not predict field performance.

Files are in `detection/results/obj3_estimator/`: `honest_J.csv` (J per interval, per operator and
setup) and `calibration.csv`.

![Honest-day J](detection/results/obj3_estimator/honest_J.png)

- **What it shows.** J on the honest day, in each of the 48 intervals. Top row: the loss-corrected
  verifier. Bottom row: the baseline without the loss correction. Left: the substation meter alone.
  Right: five meters. Each line is one value of p, from light (2%) to dark (20%), and the dashed line is
  the threshold. The vertical axis is logarithmic.
- **What to notice.** The top row stays far below the threshold all day. In the bottom row the lightest
  lines cross it. This is the effect of the missing losses, which the paper's RQ2 is about.

### Discussion

- **The false alarms come from the losses.** On an honest day nobody cheats, yet the substation meter
  reads more than LinDistFlow expects, by exactly the losses it leaves out. The estimator cannot tell
  this from bad data, and an undelivered negawatt would leave the same mark.
- **The loss correction removes this.** The loss estimate $\hat{L}$ is computed from the market's own
  flows and recovers 95.3% of the losses (objective 2), so almost no honest mismatch is left.

---

## Objective 4: the smallest false claim the estimator detects (paper Sec. IV-D to IV-F, V-D, V-E, RQ3)

### Aim

- **Scenario 1.** For every bus 2–33, at intervals 7 and 39, for both setups and all four values of p: the
  smallest false claim c* that raises the alarm, by a scan followed by bisection on the full AC chain
  (approach A), and from the closed form (approach B, paper Eq. (15)).
- **Scenario 3.** Night against peak, from scenario 1.
- **Outputs:** a detectability map, the thresholds table, and the closed form against the full search.

### What was built

- **To check it yourself:** from `detection/`, run `run_objective4.py` (it rewrites the results folder named
  below), and `pytest -q` for the tests (`test_claims.py` and `test_objective4.py`). The commands are in the Run section above.
- **Functions:** `run_objective4.scenario1` and `run_objective4.scenario3`, on top of
  `claims.smallest_claim_kw` and `claims.closed_form_claim_kw`.
- **The run** takes 22,820 AC solves. Over all of them the largest final mismatch is
  $9.98 \times 10^{-9}$ pu, and the largest power-balance error is 0.0002 kW.
- **The file has two operators.** `scenario1_thresholds.csv` has 1,024 rows: 32 buses × 2 intervals ×
  2 setups × 4 values of p × 2 operators. **The paper's 512 thresholds are the loss-corrected rows.**
- **Tests:** `test_claims.py` checks the search and the agreement of the two methods on linear data;
  `test_objective4.py` checks the scenario tables and the self-check.

### Results

**Terms used here.**
- **A false claim of c kW** at a bus: the user sold c kW of negawatts but did not reduce its load, so its
  real load is c kW above its schedule. The operator still expects the schedule.
- **c\*** is the smallest false claim at a bus that raises the alarm. Anything smaller stays hidden, so
  a higher c* means a claim is easier to hide.
- **Caught** means c* is no larger than what the user really sold. **Hidden** means the user could
  deliver nothing without an alarm.
- **Real-sale claims:** a false claim can be at most the negawatts the seller actually sold. There are 19
  distinct real sellers (19 at interval 7, one at interval 39, the user at bus 11 selling in both), so
  20 seller-intervals × 2 setups × 4 values of p = 160 real-sale claims for one operator.

**Scenario 1, loss-corrected verifier.**
- **Almost nothing is caught.** The 512 thresholds range from 7.47 to 290.3 kW, while real sales range
  only from 4.3 to 9.58 kW. The threshold is a median 8.9 times the sale (range 0.8–39.4).
- **Only 3 of the 160 real-sale claims are caught:** buses 19, 21 and 22, at interval 7, with five meters
  and p = 2%. Their thresholds, 7.47–7.49 kW, are just below their sales of 8.6–9.6 kW.
- **Table II of the paper** (minimum, median and maximum over the 32 buses and the four values of p):

  | Setup | Interval | Min (kW) | Median (kW) | Max (kW) | Real sale (kW) |
  |---|---|---|---|---|---|
  | 5 meters | 7 | 7.5 | 65.9 | 212.7 | ≤ 9.58 |
  | 5 meters | 39 | 14.5 | 87.7 | 290.3 | 7.75 |
  | Substation | 7 | 37.7 | 72.5 | 180.2 | ≤ 9.58 |
  | Substation | 39 | 48.7 | 95.6 | 245.4 | 7.75 |

- **Where on the feeder.** At night (interval 7) with p = 2%:

  | Buses | c*, substation meter alone | c*, five meters |
  |---|---|---|
  | 2–6, the main feeder near the substation | 39.0–40.4 kW | 64.8–67.2 kW |
  | 7–18, the main feeder behind meter 6–7 | 37.7–38.9 kW | 22.7–23.4 kW |
  | 19–22, the lateral behind meter 2–19 | 40.3–40.4 kW | 7.5 kW |
  | 23–25, the lateral behind meter 3–23 | 39.5–39.8 kW | 26.2–26.4 kW |
  | 26–33, the lateral behind meter 6–26 | 38.2–38.9 kW | 20.0–20.3 kW |

  With the substation meter alone, location barely matters, because the whole feeder lies below the
  meter. With five meters the threshold falls in steps set by the smallest metered subtree that contains
  the bus: highest at buses 2–6, lowest at the short lateral 19–22, whose meter covers four buses.
- **It rises with the schedule uncertainty p.** From p = 2% to 20%, the median over buses and both
  intervals grows from 24.6 to 138.0 kW with five meters and from 44.5 to 199.0 kW with the substation
  meter.
- **Night against peak** (five meters, p = 2%): the thresholds are mostly higher at the evening peak
  than at night: 87.5–92.1 against 64.8–67.2 kW on the trunk, 30.8–32.4 against 22.7–23.4 kW on the main
  branch, and 14.5 against 7.5 kW on lateral 19–22. More load below each meter adds schedule
  uncertainty (`scenario3_night_vs_peak.csv`).
- **Closed form against the full search.** The AC chain lies below the closed form by 3.6% on average
  (median 2.8%, at most 11.6%, over the 512 thresholds). The claim also raises the losses on the path to
  the meter, so the reading rises by slightly more than c and the AC search alarms a little sooner.

Files are in `detection/results/obj4_detectability/`:
- `scenario1_thresholds.csv`: columns `c_star_kw` (approach A), `c_closed_form_kw` (approach B),
  `nw_sold_kw`, `status`, `calibrated` and `j_honest`;
- `scenario3_night_vs_peak.csv`;
- `run_info.csv`;
- `scenario2_groups.csv` and `scenario2_table.md` (see the last section).

![Detectability map, loss-corrected operator](detection/results/obj4_detectability/detectability_map.png)

- **What it shows.** c* at every bus, for the loss-corrected operator. Top row: the substation meter
  alone. Bottom row: five meters. Left: night (interval 7). Right: the evening peak (interval 39). Each
  line is one value of p, from light (2%) to dark (20%). The black dashes are the negawatts each bus
  really sold; a bus with no dash sold nothing. The vertical axis is logarithmic.
- **What to notice.** Almost every line lies far above the dashes: a user could claim several times its
  real sale without an alarm. The one exception is the lightest line at buses 19–22, at night with five
  meters, which dips below the dashes at buses 19, 21 and 22.

### Discussion

- **Why the tested verifier is weak.** For one meter, the threshold is 1.96 standard deviations of the
  meter mismatch (paper Eq. (16)): a statistical factor times the uncertainty of the mismatch. Sales of
  4–10 kW cannot stand out against subtrees that carry tens to hundreds of kW. For the substation meter at
  interval 7, the meter term is 19.9 kW (1% of the expected reading of 1,987 kW), the schedule term is
  p·U with U = 456 kW, and the honest offset δ0 is 2.4 kW. The meter term exceeds the schedule term only
  below p ≈ 4.4%; at p = 2% it supplies about 83% of the variance.
- **Why lateral 19–22 is the exception.** Meter 2–19 sees only four buses and carries a small flow.
  Its σ, 1% of its reading, is only 1.46 kW at night. The other meters' σ are larger: 4.97 kW (3–23),
  4.69 kW (6–26), 6.13 kW (6–7) and 19.87 kW (the substation meter). So a claim behind 2–19 is a large
  share of what its meter reads.
- **A seller outside every meter's subtree is invisible** (c* = ∞). Here every bus lies below at least one
  meter, since the substation meter covers the whole feeder.
- **What might help (not tested).** A meter on every lateral, a smart meter at each user, and voltage or
  reactive-power measurements (paper Sec. V-E).

---

## The research questions, answered

- **RQ1: how wrong is the clearing model?** LinDistFlow overestimates the voltage at all 1,536
  bus-intervals, by at most 1.57 × 10⁻³ pu, and no AC voltage falls below 0.9 pu. Its branch flows are
  short by exactly the downstream losses, 1,617.6 kWh over the Base day. With active-power limits cut to
  70%, 26 branch overloads are hidden, by up to 3.85%.
- **RQ2: does the loss correction keep the verifier silent on honest days?** Yes. The honest-day J stays
  below 0.05 in every interval. This covers model error only: the honest readings contain no forecast
  error.
- **RQ3: how large a false claim can hide?** The detection thresholds range from 7.47 to 290.3 kW, a
  median 8.9 times the nW actually sold. Only 3 of the 160 real-sale claims are caught, all on one short
  lateral, at night, with five meters and p = 2%. With the tested meters, a verifier built on the
  cleared schedule cannot verify typical negawatt sales of 4–10 kW.

## Assumptions and limits

- **Every threshold is a deterministic best case for the operator.** The meters have no noise, and
  honest users follow their schedules exactly.
- **One feeder, one cleared day, active-power meters only.** The paper does not vary the storage
  design: the verifier sees the cloud energy storage only as group sums at the four storage buses.
- **The schedule-uncertainty model p·|u| is assumed,** not calibrated on forecast data.
- **The estimator treats each interval separately and assumes Gaussian errors.** The chi-square test runs
  per interval, so the daily chance of any false alarm exceeds 5%.
- **The seller cannot tamper with meters or the schedule,** and a false claim changes only active power.
- **Limit checks use the sending end of each branch only.** The receiving end carries slightly less
  power, so this is the stricter end for flows in the normal direction.
- **The two models disagree on direction twice.** LinDistFlow and AC disagree on the direction of P on
  branch 6–26 at intervals 28 and 31, in both runs, where the flow is close to zero and reverses.
- **Meter σ has no lower bound.** A meter whose predicted reading were zero would get σ = 0. This does
  not happen at intervals 7 and 39.
- **Each meter's σ is set from its predicted reading,** so the weights stay fixed as the claim grows.
- **Three code-level gaps are known and remain.** The branch order that
  `lindistflow.lindistflow` relies on (each branch's from-bus solved first) is not checked by
  `network.make_network`; the claim search's cache hands back its own stored array; and two outputs
  have no test: no test case produces the "caught" label, and `scenario2_markdown` has no test. None of
  them changes the committed results.

## Baseline operator and group claims

The sections above follow the loss-corrected verifier. The code also runs the comparisons below.

- **The baseline operator** uses LinDistFlow without the loss estimate. On the honest day it raises
  false alarms in 3 of its 8 combinations of meter setup and p: the substation meter alone at p = 2%
  (48 of 48 intervals) and 5% (23 of 48), and five meters at p = 2% (29 of 48). The run prints these as
  "combinations needing calibration: 3 of 16", counting both operators. The loss-corrected operator needs
  none.
- **Calibration** widens each meter's σ by the largest error that meter showed on the honest day, so the
  honest day no longer alarms. For the substation meter this is 106.25 kW, exactly the peak feeder loss.
  Afterwards the baseline is nearly blind: with the substation meter alone at p = 2% its thresholds at
  night are 144.9–156.8 kW, against 37.7–40.4 kW for the loss-corrected operator. Its thresholds go up
  to 299.3 kW (the baseline rows of `scenario1_thresholds.csv`; the widenings are in `calibration.csv`).
- **Over both operators,** 6 of 320 real-sale claims are caught (3 for each operator), all with five
  meters at p = 2%, at buses 19, 21 and 22.
- **Groups of sellers claiming together** (scenario 2, interval 7): the smallest factor f* of their real
  sales that raises the alarm. With five meters at p = 2%, the loss-corrected operator catches six of the
  seven groups before they fail to deliver all they sold; zone 2–6 (buses 3, 5, 6) is never caught,
  because the substation meter is the only one that sees it. The full table is in
  `detection/results/obj4_detectability/scenario2_table.md`.
- **Night against peak, baseline:** a claim is harder to hide at the peak in only 32% of cases for the
  baseline, against 100% for the loss-corrected operator, because the baseline's honest J is already
  higher at the peak.
