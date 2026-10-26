"""The paper FRB/US driver (needs .venv-frbus and the FRB/US files; skipped otherwise)."""
import numpy as np
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import policy as P
from roomtocut.utils import io

pytestmark = pytest.mark.skipif(not P.FrbusDriver.available(io.ROOT),
                                reason="FRB/US venv or data not installed (setup/frbus.sh)")


@pytest.fixture(scope="module")
def check5():
    return D.check5_frbus(D.cfg())


def test_frbus_check5_baseline_floor_and_bound(check5):
    r = check5
    assert r["baseline_max_dev"] < 1e-6
    assert r["min_rff_bound_run_minus_floor"] >= -1e-9
    assert r["pre_binding_max_diff"] < 1e-9 and r["nonbinding_max_diff"] < 1e-9


def test_frbus_check5_symmetry_at_a_tenth_of_the_unit_shock(check5):
    # check 5 criterion (author decision 2026-10-25, before the freeze): symmetric within 1% at
    # one tenth of the unit shock
    assert check5["asymmetry_tenth_shock"] < 0.01


def test_frbus_unit_shock_asymmetry_is_recorded(check5):
    # at the unit shock the asymmetry (2.6% in the dry run of 2026-10-25) is a property of the
    # model, which is nonlinear in logs; reported, not a pass criterion. Recorded so that a change
    # in the model or the shock is noticed.
    assert 0.01 <= check5["asymmetry"] < 0.05
    assert check5["asymmetry"] > check5["asymmetry_tenth_shock"]


def test_inertial_rule_coefficient_matches_config():
    drv = P.FrbusDriver(io.ROOT, 1)
    try:
        cf = drv.coeffs()
    finally:
        drv.close()
    c = D.cfg()
    assert cf["y_rffintay_3"] == pytest.approx(max(c["rules"]["inertia"]))
    assert cf["y_rffintay_2"] == pytest.approx(1.0)
    assert np.isfinite(cf["y_ebfi_1"])
