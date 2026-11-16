"""The paper audit run (post-freeze deviation 1): hooks leave the frozen output unchanged; the
post-processing (C1-C3) recovers planted values. Synthetic inputs only; no model is solved."""
import numpy as np
import pandas as pd

from roomtocut.analysis import analysis as a
from roomtocut.analysis import audit as au


def _runs(nq=60):
    t = np.arange(nq)
    gap_b = -2.0 * np.exp(-t / 6.0)              # recovers to -0.5 at t = ceil(6 ln 4) = 9
    gap_n = -1.0 * np.exp(-t / 6.0)
    i_b = np.where(t < 5, 0.125, 0.125 + 0.1 * (t - 4))
    i_n = 3.875 - 2.0 * np.exp(-t / 6.0)
    mk = lambda i, g: {"i": i, "gap": g, "u_gap": -0.41 * g, "pi": 0 * g}
    return {"noshock": {"i": np.full(nq, 3.0)}, "nobound": mk(i_n, gap_n),
            "bound": mk(i_b, gap_b), "fisc_1": mk(i_b, gap_b + 0.1), "fisc_2": None}


def test_recovery_quarter():
    x = np.array([-3, -2, -1, -0.4, -0.6, -0.3, -0.2])
    assert au.recovery_quarter(x, lambda v: v >= -0.5) == 5
    assert au.recovery_quarter(np.full(4, -1.0), lambda v: v >= -0.5) == 4     # censored
    assert au.recovery_quarter(np.full(4, 0.0), lambda v: v >= -0.5) == 0


def test_summarise_hook_keeps_frozen_row():
    c = a.cfg()
    inp = {"policy": {"i0": 3.875}}
    runs = _runs()
    frozen = a.summarise if not getattr(a, "_audit_hooks", False) else au._frozen_summarise
    r0 = frozen((1, 2), dict(runs), c, inp)
    r1 = au.summarise_audit((1, 2), dict(runs), c, inp)
    for k, v in r0.items():
        assert (v == r1[k]) or (isinstance(v, float) and np.isnan(v) and np.isnan(r1[k]))
    assert all(k.startswith("aud_") or k == "_paths" for k in set(r1) - set(r0))
    assert r1["aud_rec_gap_q"] == 9
    assert r1["aud_fiscgain60_1"] == 60 * 0.1 or abs(r1["aud_fiscgain60_1"] - 6.0) < 1e-9
    assert "fisc_2" not in r1["_paths"]


def test_c1_crosstab_and_identity():
    tab = pd.DataFrame({"cell": [0, 0, 1, 1], "draw": [0, 1, 0, 1],
                        "C": [1.0, 4.0, 3.5, 2.0], "C_gross": [1.8, 4.9, 4.4, 2.9],
                        "C_noshock": [0.8, 0.9, 0.9, 0.9], "h3_Q": [0, 5, 3, 0]})
    r = au.c1_room(tab, "nk", room=3.75)
    assert r["net_exceedance_share"] == 0.25          # only C = 4.0
    assert r["gross_exceedance_share"] == 0.5         # 4.9 and 4.4
    assert r["gross_equals_net_vs_room_minus_C0"]
    assert r["simulated_binding_share"] == 0.5
    assert sum(x["pairs"] for x in r["crosstab_pairs"]) == 4
    assert r["cells"]["majority_of_draws_bind"] == 2


def test_c2_monotone():
    tab = pd.DataFrame({"cell": [0, 1, 2], "draw": [0, 0, 0], "C": [1.0, 2.0, 3.0],
                        "C_gross": [3.0, 5.0, 7.0], "C_noshock": [0.5] * 3})
    out = au.c2_tools(tab, i0=3.875, elb=0.125)
    s = [x["gross_exceedance_share"] for x in out]
    assert s[0] == 2 / 3 and s[-1] == 1 / 3 and all(a >= b for a, b in zip(s, s[1:]))


def test_compare_exact():
    assert au.compare({"a": 1.0, "b": [float("nan")]}, {"a": 1.0, "b": [float("nan")]}) == []
    d = au.compare({"a": 1.0000000000000002}, {"a": 1.0})
    assert len(d) == 1
    assert au.compare({"a": 1, "aud_x": 2}, {"a": 1}, subset_keys=True) == []
