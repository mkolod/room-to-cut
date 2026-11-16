"""Descriptive FRB/US breakdown by grid dimension (author decision 2026-10-29)."""
import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "frbus_by_grid", ROOT / "room_to_cut/analysis/descriptive/frbus_by_grid.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

GRID = {"reversal_R": [0.25, 0.5, "rho2001", 1.0], "speed_quarters": [4, 8, 12],
        "drawdown_d": [0.2, 0.4, "d2000"], "financing_w": [0.0, 0.5, 1.0]}


def test_grid_order_matches_resolve_grid():
    from roomtocut.measure.shock import resolve_grid
    lab = M.grid_labels(GRID)
    cells = resolve_grid(GRID, rho2001=0.9, d2000=0.468)
    assert len(lab) == 108
    for c in cells:
        row = lab.loc[c["cell"]]
        assert row["reversal_R"] == str(c["R_label"])
        assert row["drawdown_d"] == str(c["d_label"])
        assert float(row["financing_w"]) == c["w"] and int(row["speed_quarters"]) == c["speed"]


def test_summary_on_planted_cells():
    """C = 5 only in cells with w = 1, else 1; binds where C > room."""
    lab = M.grid_labels(GRID)
    pc = pd.DataFrame({"cell": lab["cell"],
                       "C": [5.0 if w == "1.0" else 1.0 for w in lab["financing_w"]]})
    pc["h3_binds"] = (pc["C"] > 3.75).astype(float)
    df = M.build({"per_cell": {"frbus": pc.to_dict("records")}}, {"grid": GRID})
    allrow = df[df.dimension == "all"].iloc[0]
    assert allrow.n_cells == 108 and allrow.cells_C_above_room == 36
    w = df[df.dimension == "financing_w"].set_index("value")
    assert w.loc["1.0", "share_binds"] == 1.0 and w.loc["0.0", "share_binds"] == 0.0
    d = df[df.dimension == "drawdown_d"].set_index("value")
    assert all(d["cells_C_above_room"] == 12) and d.loc["d2000", "uses_d2000"]
    assert not d.loc["0.2", "uses_d2000"]
    wd = df[df.dimension == "financing_w x drawdown_d"]
    assert len(wd) == 9 and wd.n_cells.sum() == 108


def test_stored_csv_matches_findings():
    import yaml
    f = yaml.load(M.FINDINGS.read_text(), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    df = M.build(f, yaml.safe_load(M.CONFIG.read_text()))
    stored = pd.read_csv(M.OUT, dtype={"value": str})
    assert list(stored.value) == list(df.value)
    assert (stored.cells_C_above_room == df.cells_C_above_room).all()
    assert ((stored.C_median - df.C_median).abs() < 1e-4).all()
