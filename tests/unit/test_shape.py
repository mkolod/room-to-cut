"""Shape checks of the frozen code on SYNTHETIC inputs that copy only the shape of the
real inputs (which rows, ids and cells exist or are missing), never their values (author request
2026-10-26, before tag v2). Values are simulated. Skipped where the raw pulls are absent."""
import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import analysis as A
from roomtocut.analysis import dryrun as D
from roomtocut.analysis import load as L
from roomtocut.utils import io


def _need():
    if not (io.paths()["raw"] / "jst_macrohistory" / L.PULL / L.JST_FILE).exists():
        pytest.skip("raw pulls not present")


def shaped_jst(c, rng) -> pd.DataFrame:
    """The real panel's country-year rows and missingness mask, filled with a simulated panel."""
    mask = L.jst_panel(c).set_index(["country", "year"]).isna()   # only the mask is kept
    sim = D.simulated_inputs(rng)["jst_panel"]
    names = sorted(mask.index.get_level_values(0).unique())
    sim["country"] = sim.country.map(dict(enumerate(names)))
    sim = sim.set_index(["country", "year"]).reindex(mask.index)[list(mask.columns)]
    return sim.mask(mask.to_numpy()).reset_index()


def shaped_inputs(c, rng) -> dict:
    """Every run_all input with the real ids and missingness and simulated values."""
    inp = D.simulated_inputs(rng)
    real = L.load_real(c)
    out = dict(inp)
    nipa, _ = D.synthetic_nipa()
    assert nipa.index.equals(real["nipa"].index)
    out["nipa"] = nipa.mask(real["nipa"].isna().to_numpy())
    ids = real["io_tables"].drop(columns="value")
    key = ["year", "level", "commodity", "user"]
    use = ids[ids.table == "use"][key].drop_duplicates().assign(u=rng.uniform(10, 100))
    io_ = ids.merge(use, on=key, how="left")
    share = rng.uniform(0.2, 0.8, len(io_))
    io_["value"] = np.where(io_.table == "use", io_.u, io_.u.fillna(50.0) * share)
    io_.loc[~io_.reported, "value"] = 0.0
    out["io_tables"] = io_.drop(columns="u")
    hs = real["hs_monthly"][["month", "hs"]].copy()
    hs["value"] = rng.uniform(1, 20, len(hs))
    out["hs_monthly"] = hs
    out["jst_panel"] = shaped_jst(c, rng)
    out["end"], out["scenario_probs"] = real["end"], None
    out.pop("jst_ind_dryrun")
    return out


def test_jst_block_runs_on_the_real_shape():
    _need()
    c = A.cfg()
    panel = shaped_jst(c, np.random.default_rng(1))
    out = A.jst_block(panel, c, np.random.default_rng(2), reps=99)
    assert set(out["excluded_countries"]) == {"Canada", "Ireland"}
    assert out["n_peaks"] > 0 and all(r["n"] > 0 for r in out["est"]["by_h"].values())
    assert out["price_runs"]["eq"]["runs_coded"] > 0


def test_run_all_rules_family_runs_on_the_real_shape():
    _need()
    c = A.cfg()
    inp = shaped_inputs(c, np.random.default_rng(3))
    res = A.run_all(inp, c, draws=4, models=["rules"], jst_reps=19, cells_subset=[0, 53, 107])
    assert "H1" in res and "rules" in res["verdicts"] and res["JST"]["excluded_countries"]
