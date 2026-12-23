"""FRB/US and NK families at the real start (load.FRBUS_START, 2026Q3) on LONGBASE,
with the dry run's unit shocks and SYNTHETIC inputs only (no real D, mu, W0 or r*). Smoke test
before tag v2; skipped where .venv-frbus or the FRB/US files are absent. No response is
asserted on, only that the solves, the floor and the credit sizing complete."""
import copy

import numpy as np
import pytest

from roomtocut.analysis import analysis as A
from roomtocut.analysis import dryrun as D
from roomtocut.analysis import load as L
from roomtocut.analysis import policy as P
from roomtocut.utils import io

pytestmark = pytest.mark.skipif(not P.FrbusDriver.available(io.ROOT),
                                reason="FRB/US venv or data not installed (setup/frbus.sh)")


def test_check5_mechanics_at_the_real_start():
    """Baseline reproduced, floor respected, bound run equal to the no-bound run before the floor
    binds and when it never binds, at 2026Q3. The floor holds to 1e-6 pp: at 2026Q3 three quarters
    sit between 1e-9 and 1e-6 pp below it (solver precision; P.spell counts the floor within
    1e-6), so check 5's strict 1e-9 floor criterion is not used here."""
    c = copy.deepcopy(A.cfg())
    c["frbus"]["dryrun_start"] = L.FRBUS_START
    r = D.check5_frbus(c)
    ok = (r["baseline_max_dev"] < 1e-6, r["min_rff_bound_run_minus_floor"] >= -1e-6,
          r["pre_binding_max_diff"] < 1e-9, r["nonbinding_max_diff"] < 1e-9,
          r["asymmetry_tenth_shock"] < 0.01, "error" not in r["mce"])
    assert all(ok), ok


def test_credit_sizing_nk_and_frbus_run_at_the_real_start():
    c = A.cfg()
    inp = D.simulated_inputs(np.random.default_rng(0))
    inp.pop("jst_ind_dryrun")
    inp["frbus_start"] = L.FRBUS_START
    res = A.run_all(inp, c, draws=2, n_jobs=4, models=["nk", "frbus"], jst_reps=19,
                    cells_subset=[0, 107])
    b = np.asarray(res["credit_basis_frbus"], float)
    assert b.shape == (5, 5) and np.isfinite(b).all() and np.linalg.matrix_rank(b) == 5
    for m in ("nk", "frbus"):
        assert res["verdicts"][m]["n_failed_pairs"] == 0
    assert res["verdicts"]["frbus"].get("n_pairs_with_any_failed_run", 0) == 0
    # NK: only the H4a learning runs may fail (the divergent runs reported in the dry run)
    fr = res["_tables"]["nk"].failed_runs.fillna("")
    assert all(x.startswith("h4a_") for s in fr for x in s.split(",") if x)
