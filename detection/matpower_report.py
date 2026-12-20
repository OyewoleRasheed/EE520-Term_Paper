"""Read the saved MATPOWER power-flow report for case33bw (`Matpower_Power_Flow_33bus.txt`).

The report is the reference for objective 1. Its values are rounded: |V| and angles to 3 decimals,
branch P and Q to 2 decimals (MW, MVAr), branch P losses to 3 decimals.
"""
from pathlib import Path

import pandas as pd

import paths


def _rows(section: str):
    """Lines of a report section whose first token is an integer, split into tokens."""
    for line in section.splitlines():
        tokens = line.split()
        if tokens and tokens[0].isdigit():
            yield tokens


def _num(token: str) -> float:
    token = token.rstrip("*")
    return 0.0 if token == "-" else float(token)


def read_report(path=paths.MATPOWER_REPORT) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bus table (bus, vm, va_deg) and branch table (branch, from_bus, to_bus, p_from_mw,
    q_from_mvar, p_to_mw, q_to_mvar, loss_mw, loss_mvar), ties included. The report's total P loss
    is kept in `branches.attrs["total_loss_mw"]`."""
    text = Path(path).read_text().replace("\r", "")
    bus_part = text.split("Bus Data", 1)[1].split("Branch Data", 1)[0]
    branch_part = text.split("Branch Data", 1)[1]

    buses = pd.DataFrame(
        [(int(t[0]), _num(t[1]), _num(t[2])) for t in _rows(bus_part)],
        columns=["bus", "vm", "va_deg"],
    )
    cols = ["p_from_mw", "q_from_mvar", "p_to_mw", "q_to_mvar", "loss_mw", "loss_mvar"]
    branches = pd.DataFrame(
        [(int(t[0]), int(t[1]), int(t[2]), *map(_num, t[3:9])) for t in _rows(branch_part)],
        columns=["branch", "from_bus", "to_bus", *cols],
    )
    total = [line for line in branch_part.splitlines() if "Total:" in line][-1].split()
    branches.attrs["total_loss_mw"] = float(total[1])
    return buses, branches
