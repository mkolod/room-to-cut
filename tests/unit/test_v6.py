"""v6 (post-freeze): borderline selection for the refit, the add-factor override hooks, and the
completeness of the stored v6 outputs."""
import numpy as np
import pandas as pd
import pytest
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import v6 as v6
from roomtocut.utils import io


def test_borderline_selection_takes_the_closest_on_each_side():
    t = pd.DataFrame({"cell": range(30), "draw": [0] * 30,
                      "G": np.r_[np.linspace(0.001, 0.3, 15), -np.linspace(0.001, 0.3, 15)],
                      "binds": [True] * 15 + [False] * 15})
    b = v6.borderline(t)
    assert len(b) == 2 * v6.REFIT_N
    assert b.binds.iloc[:v6.REFIT_N].all() and not b.binds.iloc[v6.REFIT_N:].any()
    assert np.allclose(sorted(b.G[b.binds]), sorted(t.G[t.binds].nsmallest(v6.REFIT_N)))
    assert np.allclose(sorted(b.G[~b.binds]), sorted(t.G[~t.binds].nlargest(v6.REFIT_N)))


def test_override_hooks_route_only_the_given_pair():
    ovr = {(3, 7): np.arange(60.0)}
    imp, ci, frozen_ci = v6._override_hooks(ovr)
    c = a.cfg()
    inp = {"z1": {"W0_over_Y": 2.0}, "dbar": 0.466}
    cell = {"cell": 3, "R": 1.0, "R_label": "1.0", "speed": 4, "d": 0.4, "w": 1.0}
    dr = {"draw": 7, "A_AI": 0.4, "rho2001": 1.0, "bh": np.zeros(5) - 1, "bl": np.zeros(5)}
    x = imp(cell, dr, c, inp, 60)
    assert np.array_equal(ci(x, np.eye(5), 60), np.arange(60.0))
    y = imp(cell, {**dr, "draw": 8}, c, inp, 60)
    assert "_ovr" not in y
    assert np.allclose(ci(y, np.eye(5), 60), frozen_ci(y, np.eye(5), 60))


def _load(name):
    f = io.ROOT / "room_to_cut/analysis/v6" / f"{name}.yaml"
    if not f.exists():
        pytest.skip(f"{name} not run here")
    return yaml.safe_load(f.read_text())


def test_zeroinv_complete():
    z = _load("zeroinv_summary")
    assert z["n_draws_replaced"] == 59
    for fam in ("rules", "nk", "frbus"):
        f = z["families"][fam]
        assert f["pairs_run"] == f["pairs_expected"]
        assert f["zeroinv"]["pairs"] == f["frozen"]["pairs"]


def test_samedraw_complete():
    s = _load("samedraw_summary")
    for fam in ("rules", "frbus"):
        f = s["families"][fam]
        assert f["complete"]
        assert len(set(f["pairs_per_element"].values())) == 1


def test_refit_converged():
    r = _load("refit")
    assert len(r["cases"]) == 2 * v6.REFIT_N
    assert r["median_abs_miss_after"] < 0.01
