"""v5 (post-freeze): draw substitution for the leave-1928-30-out sensitivity and the
draw-ID-clustered Monte Carlo error."""
import numpy as np
import pandas as pd

from roomtocut.analysis import jst as J
from roomtocut.analysis import v5 as v5


def _est(seed):
    r = np.random.default_rng(seed)
    a = r.normal(size=(10, 10))
    return {"joint_mean": r.normal(size=10), "joint_cov": a @ a.T / 10}


def test_substituted_paths_keep_the_stream():
    e0, e1 = _est(1), _est(2)
    r0, r1 = np.random.default_rng(7), np.random.default_rng(7)
    h0, l0 = J.draw_paths(e0, 200, r0)
    h1, l1 = J.draw_paths(e1, 200, r1)
    # the generator is in the same state afterwards: later draws (import element, r*) unchanged
    assert np.array_equal(r0.integers(0, 10**9, 50), r1.integers(0, 10**9, 50))
    # the same standard normals: mapping each draw back with its own (eigh) factor agrees
    def std(e, h, l):
        s, u = np.linalg.eigh(e["joint_cov"])
        z = np.empty((len(h), 10))
        z[:, 0::2], z[:, 1::2] = h, l
        return (z - e["joint_mean"]) @ u / np.sqrt(np.abs(s))
    assert np.allclose(std(e0, h0, l0), std(e1, h1, l1), atol=1e-8)
    # the new draws have the new mean
    z = np.empty((200, 10))
    z[:, 0::2], z[:, 1::2] = h1, l1
    assert np.allclose(z.mean(0), e1["joint_mean"], atol=4 * np.sqrt(np.diag(e1["joint_cov"]) / 200).max())


def test_draw_clustered_se():
    # 3 cells x 4 draws; the indicator depends on the draw only: the SE is that of 4 values
    t = pd.DataFrame({"cell": np.repeat([0, 1, 2], 4), "draw": np.tile([0, 1, 2, 3], 3)})
    x = np.tile([1.0, 0.0, 1.0, 1.0], 3)
    s = v5.by_draw(t, x)
    assert list(s) == [1.0, 0.0, 1.0, 1.0]
    assert np.isclose(v5.mc_se(s), np.std([1, 0, 1, 1], ddof=1) / 2)


def test_loo_summary_complete_and_frozen_column_matches_the_record():
    """The leave-1928-30-out summary covers every chunk, cell and pair, and its frozen column
    reproduces the stored frozen FRB/US H2 statistic and binding share (v4 summary)."""
    import yaml
    from roomtocut.utils import io
    d = io.ROOT / "room_to_cut/analysis/v4"
    s = yaml.safe_load((d / "loo_summary.yaml").read_text())
    assert s["chunks_found"] == 24 and s["cells_missing"] == []
    assert s["frozen"]["pairs"] == s["loo"]["pairs"] == 21600
    chunks = [yaml.safe_load((d / f"loo_{k}_of_24.yaml").read_text()) for k in range(24)]
    assert sum(c["pairs"] for c in chunks) == 72 * 200
    assert sorted(x for c in chunks for x in c["cells"]) == sorted(set(x for c in chunks for x in c["cells"]))
    fz = yaml.safe_load((d / "summary.yaml").read_text())["families"]["frbus"]["frozen"]
    assert np.isclose(s["frozen"]["H2_frozen_stat_tools0"]["P_room"], fz["H2_tools0"]["P_room"])
    assert s["frozen"]["H2_frozen_stat_tools0"]["verdict"] == fz["H2_tools0"]["verdict"]
    assert np.isclose(s["frozen"]["binding"], fz["simulated_binding_share"])
