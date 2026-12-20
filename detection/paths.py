"""Paths to the repo's inputs and to this phase's results. Phase 2 only reads outside `detection/`."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARKET = REPO / "market_model"
BRANCH_CSV = MARKET / "33_bus_branch_data.csv"
CASE33BW = REPO / "matpower" / "case33bw.m"
MATPOWER_REPORT = REPO / "matpower" / "Matpower_Power_Flow_33bus.txt"
RESULTS = REPO / "detection" / "results"
