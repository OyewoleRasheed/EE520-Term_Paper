# Verifying Peer-to-Peer Negawatt Trades with AC Power Flow and State Estimation

How Large a False Claim Can Hide on a Distribution Feeder?

EE520 term paper, King Fahd University of Petroleum and Minerals (KFUPM).
Authors: Ezzeldin Ismail and Rasheed Oyewole. Instructor: Dr. Abdulaziz Al-Qwbaiban.

This repository holds the code and saved results behind the term paper.

## What this is

32 users on the IEEE 33-bus feeder trade kilowatts and negawatts (promised consumption reductions) in a
peer-to-peer market with four cloud energy storage units. No meter reads a reduction, and the market's
network model, LinDistFlow, leaves out losses. The paper asks how large a false negawatt claim the operator
can rule out from the cleared schedule and a few feeder meters.

| | Research question | Run |
|---|---|---|
| RQ1 | How wrong is the clearing model against the AC truth? | `run_objective1.py`, `run_objective2.py` |
| RQ2 | Does the loss correction keep the verifier silent on honest days? | `run_objective3.py` |
| RQ3 | What is the smallest detected false claim, and how does it compare with real sales? | `run_objective4.py` |

The code uses numpy and scipy only; MATPOWER appears only as a saved reference run. The market itself is
not in this repository: only its saved schedules and input data are included (`market_model/`), taken from
the authors' earlier work (paper refs. [12], [13]).

| Folder | Content |
|---|---|
| `detection/` | Python code, tests and saved results |
| `matpower/` | IEEE 33-bus case and the saved MATPOWER reference run |
| `market_model/` | The market's saved inputs and cleared schedules (data only) |

## Code map (all in `detection/`)

| File | What it does |
|---|---|
| `acpf.py` | Newton–Raphson AC power flow (objective 1) |
| `lindistflow.py` | The market's LinDistFlow model, recomputed to match its saved flows and voltages |
| `wls.py` | WLS state estimator and chi-square alarm (objective 3) |
| `claims.py` | Smallest false claim: full AC search and the closed form (objective 4) |
| `schedules.py`, `paths.py`, `network.py` | Read the market's saved schedules and the 33-bus data |
| `guide_figures.py`, `matpower_report.py`, `plotstyle.py` | Extra figures, reader for the saved MATPOWER report, plot style |
| `run_objective1.py` to `run_objective4.py` | The four runners |
| `tests/` | The 55 tests |

The paper cites the authors' earlier market as [12] E. Ismail, W.-S. Tan, J. Q. Ling and Y.-K. Wu, "A
peer-to-peer kilowatt and negawatt trading considering cloud energy storage," IEEE IAS Annu. Meeting, 2025,
and [13] E. Ismail, "A reinforcement learning-assisted ADMM framework for peer-to-peer kilowatt and negawatt
trading with cloud energy storage," M.Eng.Sc. thesis, Monash Univ. Malaysia, 2026.

## Quick start (about 2 minutes)

Needs Python 3 (tested with 3.13) and internet once for the packages.

Download the repository (green **Code** button on GitHub, then **Download ZIP**) and unzip it, or clone it
with `git clone` and the address from the same button. Open a terminal in the repository's main folder.

Windows PowerShell:

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r detection\requirements.txt
cd detection
$env:PYTHONUTF8="1"
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe run_objective1.py
..\.venv\Scripts\python.exe run_objective2.py
..\.venv\Scripts\python.exe run_objective3.py
..\.venv\Scripts\python.exe run_objective4.py
..\.venv\Scripts\python.exe guide_figures.py
```

Mac or Linux: use `python3 -m venv .venv`, install with `.venv/bin/python -m pip install -r detection/requirements.txt`,
run `export PYTHONUTF8=1`, and replace `..\.venv\Scripts\python.exe` with `../.venv/bin/python`.

| Command | What you should see |
|---|---|
| `pytest -q` | `55 passed` |
| `run_objective1.py` | `total_loss_kw` 202.677, `min_vm` 0.9131 at bus 18, 3 iterations |
| `run_objective2.py` | `day_ac_loss_kwh` 1617.6; `n_hidden_violations` 0 (Base) and 26 (−30%); `worst_overshoot_pct` 3.85 |
| `run_objective3.py` | `max honest J, loss-corrected` 0.044 |
| `run_objective4.py` | `n_thresholds` 1024, `n_ac_solves` 22820, mismatch about 1e-8 (about 30 s) |
| `guide_figures.py` | prints nothing; figures appear under `detection/results/` |

Saved results are already included, so everything can also be read without running anything. Re-running
rewrites `detection/results/`; the numbers are unchanged, and figure files may differ by a few bytes.
If a command fails: `ModuleNotFoundError` means the packages are missing from `.venv` (repeat the install
and call Python through `.venv`); `FileNotFoundError` means the scripts were not run from `detection/`;
`UnicodeEncodeError` means `PYTHONUTF8` was not set.

## Where the paper's numbers come from

| Paper | Result | File under `detection/results/` |
|---|---|---|
| Sec. V-A | NR loss 202.677 kW, minimum voltage 0.9131 pu at bus 18 | `obj1_validation/summary.csv` |
| Table I, Fig. 3 | LinDistFlow error on Base and −30%, 26 hidden violations | `obj2_lindistflow_error/` |
| Sec. V-C | Honest-day J of the loss-corrected verifier, at most 0.044 | `obj3_estimator/honest_J.csv` |
| Table II, Fig. 4 | Smallest detected claim c* by bus, setup and p | `obj4_detectability/scenario1_thresholds.csv` |
| Sec. V-D | Night (interval 7) against evening peak (interval 39) | `obj4_detectability/scenario3_night_vs_peak.csv` |

`scenario1_thresholds.csv` has 1,024 rows (two operators); the paper's 512 thresholds are the
loss-corrected rows.

**Headline results**
- **RQ1.** LinDistFlow overestimates the voltage at all 1,536 bus-intervals, by at most 1.57 × 10⁻³ pu, and
  misses 1,617.6 kWh of losses over the Base day (the loss estimate recovers 95.3%). With active-power limits
  at 70%, 26 branch overloads are hidden, by up to 3.85%.
- **RQ2.** With the loss correction, the honest-day J stays below 0.05 in every interval.
- **RQ3.** Thresholds range from 7.47 to 290.3 kW, against real sales of 4.3 to 9.58 kW. Only 3 of the 160
  real-sale claims are caught (buses 19, 21 and 22, interval 7, five meters, p = 2%).

**Limits.** Every threshold is a best case: exact AC meter readings with no noise, one feeder, one cleared day.

The full discussion of every result is in the paper.
