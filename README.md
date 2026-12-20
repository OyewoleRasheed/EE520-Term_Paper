\# Verifying Peer-to-Peer Negawatt Trades with AC Power Flow and State Estimation



EE520 term paper, King Fahd University of Petroleum and Minerals (KFUPM).

Authors: Ezzeldin Ismail and Rasheed Oyewole. Instructor: Dr. Abdulaziz Al-Qwbaiban.



\## What this is



32 users on the IEEE 33-bus distribution feeder trade energy in a peer-to-peer market, sharing four

cloud energy storage units. They trade kilowatts and negawatts, where a negawatt is a promised

reduction in a user's own consumption. The operator clears the market on a linear network model,

LinDistFlow, which leaves out losses, and it sees only a few meters on the feeder.



The question: can the operator's state estimator catch a user who claims a negawatt sale it never

delivered, when the model's own missing losses look just like an undelivered reduction?



The study has four objectives:



1\. Newton–Raphson AC power flow, validated against MATPOWER.

2\. The error of LinDistFlow on the market's cleared schedules.

3\. A weighted-least-squares (WLS) state estimator on the operator's LinDistFlow model, with a

&#x20;  chi-square alarm.

4\. The smallest false negawatt claim the estimator detects, per bus.



The code uses numpy and scipy only. No power-system library is used. MATPOWER appears only as a

saved reference run.



\*\*The market model is not part of this repository.\*\* It was built in separate work. Only its saved

schedules and input data are included (`market\_model/`, data files only), as the schedule the operator

expects. The detection code reads them and never re-solves the market.



\## Folders



| Folder | Content |

|---|---|

| `detection/` | Python code, tests and results for the four objectives |

| `matpower/` | The IEEE 33-bus case (`case33bw.m`) and the saved MATPOWER reference run |

| `market\_model/` | The market's saved inputs and cleared schedules (data files only) |

| `docs/guide/` | Guide to the code and the results |

| `paper/` | The paper |



\## Setup (once per machine)



Windows PowerShell, from the repository root:



```

python -m venv .venv

.\\.venv\\Scripts\\python.exe -m pip install -r detection\\requirements.txt

$env:PYTHONUTF8="1"

```



Mac or Linux, from the repository root:



```

python3 -m venv .venv

.venv/bin/python -m pip install -r detection/requirements.txt

```



\## Run



From the `detection` folder. On Windows PowerShell:



```

cd detection

..\\.venv\\Scripts\\python.exe -m pytest -q          # all tests (55)

..\\.venv\\Scripts\\python.exe run\_objective1.py     # NR validation against MATPOWER

..\\.venv\\Scripts\\python.exe run\_objective2.py     # LinDistFlow error on Base and -30%

..\\.venv\\Scripts\\python.exe run\_objective3.py     # estimator, honest day, calibration

..\\.venv\\Scripts\\python.exe run\_objective4.py     # detectability of false claims

..\\.venv\\Scripts\\python.exe guide\_figures.py      # three extra figures for objectives 1 and 2

```



On Mac or Linux, replace `..\\.venv\\Scripts\\python.exe` with `../.venv/bin/python`.



`$env:PYTHONUTF8="1"` is needed on Windows because some result files contain non-ASCII characters.

Run the objectives in order: `guide\_figures.py` reads the CSVs that objectives 1 and 2 write.



\## Results



Each runner writes CSVs and figures into its own folder under `detection/results/`. Saved copies of

all results are already included, so they can be read without running anything.



| Folder (under `detection/results/`) | Objective | Main files |

|---|---|---|

| `obj1\_validation/` | 1. NR against MATPOWER | `bus\_validation.csv`, `branch\_validation.csv`, `summary.csv`, `nr\_vs\_matpower.png` |

| `obj2\_lindistflow\_error/` | 2. LinDistFlow error (Base and −30% branch limits) | `summary.csv`, `hidden\_violations.csv`, `voltage\_error.csv`, `flow\_error.csv`, `losses.csv`, `utilization.csv`, four PNGs |

| `obj3\_estimator/` | 3. WLS honest day and calibration | `honest\_J.csv`, `calibration.csv`, `honest\_J.png` |

| `obj4\_detectability/` | 4. Smallest detected false claim | `scenario1\_thresholds.csv`, `scenario2\_groups.csv`, `scenario2\_table.md`, `scenario3\_night\_vs\_peak.csv`, `run\_info.csv`, two PNGs |



\### Headline results



\- \*\*Objective 1.\*\* The Newton–Raphson solver matches MATPOWER: 202.677 kW of feeder losses at

&#x20; nominal load.

\- \*\*Objective 2.\*\* LinDistFlow overestimates every voltage, by at most 0.0016 pu. It misses

&#x20; 1,617.6 kWh of losses over the Base day. In the −30% branch-limit run, 26 branch-intervals exceed

&#x20; their limits in AC while LinDistFlow shows them within, by up to 3.85%.

\- \*\*Objective 3.\*\* The operator that adds a loss estimate raises no false alarm on an honest day.

&#x20; The operator without it does in 3 of its 8 setups.

\- \*\*Objective 4.\*\* A false claim of a real negawatt sale is caught in only 6 of 320 cases (3 of 160

&#x20; for the loss-corrected operator): buses 19, 21 and 22, at night, with five meters and 2% pseudo-measurements.

&#x20; The smallest detectable claim ranges from 7.5 kW to 299.3 kW, while real sales are at most 9.58 kW.



\### Limits



Every detection threshold is a deterministic best case for the operator: no meter noise, and honest

users follow their schedules exactly. Meter noise was not modelled. It is expected to make false

claims easier to hide, but this was not tested. The study covers one feeder and one day.

