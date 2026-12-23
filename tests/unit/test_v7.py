"""v7 (post-freeze, stored outputs only): the refit tolerance count and the within-pair recovery
comparison."""
import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import v7 as v7
from roomtocut.utils import io


def test_fit_stats_counts_pairs_above_the_declared_tolerance():
    R = pd.DataFrame({"cell": [0, 0, 1], "draw": [0, 1, 0], "h3_Q": [0, 3, 2],
                      "G_after": [-1.0, 0.5, 2.0],
                      "miss_history": [[[0.5] * 5, [0.01] * 5], [[1.0] * 5, [0.0, 0, 0, -0.2, 0]],
                                       [[2.0] * 5, [0, 0, 0, 0, 0.05]]]})
    out = v7.fit_stats(R, tol=0.1)
    assert v7.FIT_TOL == 0.10
    assert out["above_tol"]["all"] == 1 and out["above_tol"]["binding_after"] == 1
    assert np.isclose(out["max_abs_miss_after"]["max"], 0.2)
    assert out["above_tol_before"] == 3
    assert out["above_tol_detail"]["largest_miss_adds_loss_share"] == 1.0
    assert out["above_tol_detail"]["largest_miss_year_counts"] == [0, 0, 0, 1, 0]
    assert len(out["by_step"]) == 2


def test_within_pair_uses_pairs_binding_in_both_and_censors_at_60():
    held = pd.DataFrame({"cell": [0, 0, 1, 1], "draw": [0, 1, 0, 1], "C": [1.0] * 4,
                         "h3_Q": [2, 3, 0, 4], "aud_rec_gap_q": [25, 60, 10, 30]})
    fade = pd.DataFrame({"cell": [0, 0, 1, 1], "draw": [0, 1, 0, 1], "h3_Q": [1, 2, 0, 0],
                         "aud_rec_gap_q": [22, 24, 9, 20]})
    out = v7.within_pair(held, fade)
    assert out["both"] == 2 and out["held_only"] == 1 and out["fading_only"] == 0
    assert out["held_censored_in_both"] == 1
    assert out["share_fading_longer"] == 0.0


def test_stored_v7_outputs_match_the_reported_values():
    d = io.ROOT / "room_to_cut/analysis/v7"
    f = yaml.safe_load((d / "refit_fit.yaml").read_text())
    assert f["pairs"] == 14400 and f["tolerance_pp"] == 0.1
    assert f["above_tol"]["all"] == 1095
    w = yaml.safe_load((d / "within_pair.yaml").read_text())
    assert w["both"] == 4507 and w["median_held"] == 25 and w["median_fading"] == 22
