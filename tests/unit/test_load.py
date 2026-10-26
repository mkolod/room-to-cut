"""The paper real-data loaders (src/roomtocut/analysis/load.py) and their ingest
(src/roomtocut/ingest/room_to_cut.py).

The tests check schema, row counts, date coverage, ids, vintages and missingness, never values:
no input value is printed or compared, except the target-range upper limit, which is
checked against the published figure already listed in preregistration section 0.2 (4.00 on
25 October 2026). Assertions on real data compare booleans computed first, so a failure shows no
value. Tests that need the gitignored raw pulls skip where they are absent
(python -m roomtocut.ingest.room_to_cut <source>).
"""
import json
import re

import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import analysis as A
from roomtocut.analysis import dryrun as D
from roomtocut.analysis import load as L
from roomtocut.ingest import room_to_cut as ingest
from roomtocut.utils import io


@pytest.fixture(scope="module")
def c():
    return A.cfg()


def need(source: str, fname: str):
    p = io.paths()["raw"] / source / L.PULL / fname
    if not p.exists():
        pytest.skip(f"raw pull {source}/{L.PULL}/{fname} not present")
    return p


# --- structure: what load_real returns is what the dry run builds ---------------------------------

def test_input_keys_match_the_dry_run(c):
    sim = D.simulated_inputs(np.random.default_rng(0))
    assert set(L.INPUT_KEYS) == set(sim) - {"jst_ind_dryrun"}


def test_cutoff_constants():
    assert L.END == "2026Q2" and L.FRBUS_START == "2026Q3"
    assert L.CUTOFF["bea_release"] < L.CUTOFF["pre_tag_day"] < L.CUTOFF["tag_v1_day"]


def test_cutoff_is_the_last_third_estimate_before_the_tag():
    """The archived BEA schedule: the last 'GDP (Third Estimate)' dated before 2026-10-26 is the
    2nd quarter 2026, on September 30; the next GDP release is after the tag."""
    p = need("bea_release_schedule", "schedule_full.html")
    t = re.sub(r"<[^>]+>", "\n", p.read_text(errors="replace"))
    lines = [x.strip() for x in t.split("\n") if x.strip()]
    rel = []
    months = "January|February|March|April|May|June|July|August|September|October|November|December"
    for i, x in enumerate(lines):
        if x.startswith(("GDP (", "Gross Domestic Product,")):
            date = next(lines[k] for k in range(i, i - 8, -1) if re.fullmatch(f"({months}) \\d+",
                                                                            lines[k]))
            rel.append((pd.Timestamp(f"{date} 2026"), x))
    before = [r for r in rel if r[0] < pd.Timestamp(L.CUTOFF["tag_v1_day"])]
    third = [r for r in before if "Third Estimate" in r[1]]
    assert third[-1][0] == pd.Timestamp(L.CUTOFF["bea_release"])
    assert "2nd Quarter 2026" in third[-1][1]
    after = [r for r in rel if r[0] >= pd.Timestamp(L.CUTOFF["tag_v1_day"])]
    assert after[0][0] == pd.Timestamp("2026-10-29") and "Advance Estimate" in after[0][1]


# --- provenance and secrets ----------------------------------------------------------------------

def test_checked_refuses_a_file_not_logged(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    f = raw / "src" / L.PULL / "x.json"
    f.parent.mkdir(parents=True)
    f.write_text("{}")
    log = tmp_path / "prov.jsonl"
    log.write_text(json.dumps({"file": str(f), "sha256": "0" * 64}) + "\n")
    monkeypatch.setattr(io, "paths", lambda: {"raw": raw})
    monkeypatch.setattr(io, "PROVENANCE_LOG", log)
    with pytest.raises(ValueError, match="sha256"):
        L.checked("src", "x.json")
    log.write_text(json.dumps({"file": str(f), "sha256": io.sha256_file(f)}) + "\n")
    assert L.checked("src", "x.json") == f


def test_bea_userid_is_removed_before_saving(tmp_path, monkeypatch):
    key = "SECRET-USERID-0000"
    monkeypatch.setenv("BEA_API_KEY", key)
    body = json.dumps({"BEAAPI": {"Request": {"RequestParam": [{"ParameterValue": key}]},
                                  "Results": {"Data": [{"x": 1}]}}}).encode()
    monkeypatch.setattr(ingest, "_get_json", lambda url, params, ok: (body, json.loads(body)))
    monkeypatch.setattr(io, "paths", lambda: {"raw": tmp_path})
    log = tmp_path / "prov.jsonl"
    monkeypatch.setattr(io, "PROVENANCE_LOG", log)
    (f,) = ingest.bea_nipa_api("t", {"bea_tables": [{"dataset": "D", "table": "T",
                                                     "frequency": "Q"}]})
    assert key not in f.read_text() and key not in log.read_text()


def test_raw_pulls_and_provenance_hold_no_api_key():
    import os
    keys = [os.environ.get(k, "") for k in ("FRED_API_KEY", "BEA_API_KEY", "CENSUS_API_KEY")]
    keys = [k for k in keys if len(k) > 8]
    if not keys:
        pytest.skip("API keys not in the environment")
    files = [io.PROVENANCE_LOG]
    for s in ("fred_bea", "fred_other", "bea_structures", "census_hs"):
        d = io.paths()["raw"] / s / L.PULL
        files += sorted(d.glob("*.json")) if d.exists() else []
    leaked = any(k in f.read_text(errors="replace") for f in files for k in keys)
    assert not leaked


# --- NIPA --------------------------------------------------------------------------------------

def test_fred_pulls_are_the_cutoff_vintages(c):
    ids = c["h1"]["series"]
    for key in L.FRED_NIPA.values():
        j = json.loads(need("fred_bea", f"{ids[key]}.json").read_text())
        assert (j["realtime_start"], j["realtime_end"]) == (L.CUTOFF["bea_release"],) * 2
    for sid in ("DFEDTARU", "DFEDTARL", "GDPPOT", "NROU", "UNRATE"):
        j = json.loads(need("fred_other", f"{sid}.json").read_text())
        assert (j["realtime_start"], j["realtime_end"]) == (L.CUTOFF["pre_tag_day"],) * 2


def test_nipa_schema_coverage_and_missingness(c):
    need("fred_bea", "GDP.json")
    need("bea_structures", L.BEA_STRUCTURES_TABLE)
    n = L.nipa(c)
    assert list(n.columns) == ["E", "S", "Y", "enduse_imp", "comp_inv", "dc", "w003"]
    sim, _ = D.synthetic_nipa()
    assert set(n.columns) == set(sim.columns)
    assert isinstance(n.index, pd.PeriodIndex) and n.index.freqstr.startswith("Q")
    assert str(n.index.min()) == "1985Q1" and str(n.index.max()) == "2026Q2" and len(n) == 166
    no_gaps = bool(n.drop(columns="dc").notna().all().all())
    dc_from_2020 = bool(n.dc.loc["2020Q1":].notna().all()) and bool(n.dc.loc[:"2019Q4"].isna().all())
    assert no_gaps and dc_from_2020


def test_bea_structures_table_is_the_cutoff_release():
    df, notes = L.read_bea_api(need("bea_structures", L.BEA_STRUCTURES_TABLE))
    head = next(x["NoteText"] for x in notes if x["NoteRef"] == "U50405")
    assert "LastRevised: September 30, 2026" in head and "Millions of dollars" in head
    assert {"LA001282", "W003RC"} <= set(df.SeriesCode)
    assert set(df[df.SeriesCode == "LA001282"].TimePeriod) == {
        str(p) for p in pd.period_range("2020Q1", "2026Q2", freq="Q")}


# --- import content ----------------------------------------------------------------------------

def test_io_tables_schema_years_codes_and_missingness(c):
    need("bea_io_import", L.IO_ZIP)
    t = L.io_tables(c)
    sim = D.synthetic_io({1997: 0.5}, 0.6)
    assert set(sim.columns) <= set(t.columns)
    ci = c["imports"]["io"]
    assert set(t.user) == {ci["final_use_column"]}
    s = t[t.level == "summary"]
    assert sorted(s.year.unique()) == list(range(1997, 2024))
    for tab in ("use", "import"):
        x = s[(s.table == tab) & (s.commodity.isin(ci["summary_codes"]))]
        assert len(x) == 27 and bool(x.reported.all())
        d = t[(t.level == "detail") & (t.table == tab)]
        assert set(d.year) == {2017} and set(ci["detail_codes"]) <= set(d.commodity)
        # semiconductors (334413) are not sold to equipment investment directly: the cell is blank
        # (zero) in both the use table and the import matrix; every other detail code is reported
        dd = d[d.commodity.isin(ci["detail_codes"])].set_index("commodity").reported
        assert not bool(dd["334413"]) and bool(dd.drop("334413").all())


def test_hs_monthly_schema_and_coverage(c):
    need("census_hs", "8471.json")
    h = L.hs_monthly(c)
    assert list(h.columns) == ["month", "hs", "value"]
    assert set(h.hs) == {str(x) for x in c["imports"]["hs"]["codes_main"]}
    months = pd.period_range("2010-01", "2026-08", freq="M")
    full = all(list(g.month) == list(months) for _, g in h.groupby("hs"))
    clean = bool(h.value.notna().all()) and bool((h.value >= 0).all())
    assert full and clean


# --- wealth, policy, benchmark -------------------------------------------------------------------

def test_dfa_shares_have_the_config_groups(c):
    need("fed_dfa", "dfa.zip")
    s = L.dfa_equity_shares(c)
    assert set(s) == set(c["wealth"]["dimaggio_gradient"]["dfa_map"])
    finite = all(pd.notna(v) for v in s.values())
    assert finite


def test_target_range_upper_limit_is_the_published_figure():
    """Section 0.2 lists the target range upper limit 4.00 on 25 October 2026 (seen before the
    design); the loader's i0_upper must be that number."""
    need("fred_other", "DFEDTARU.json")
    lo, hi = L.target_range()
    ok = hi == 4.00 and lo < hi
    assert ok


def test_hlw_vintage_and_rstar_cases_coincide(c):
    """O5 (author decision 2026-10-26): both r* cases take the one-sided HLW value at the final
    data point, 2026Q2; a two-sided estimate equals it there by construction."""
    p = need("nyfed_hlw", "Holston_Laubach_Williams_current_estimates.xlsx")
    assert L.hlw_final_quarter(p) == L.END
    r = L.read_hlw(p)
    contiguous = r.index.equals(pd.period_range(r.index.min(), L.END, freq="Q"))
    assert contiguous and bool(r.rstar_us_one_sided.loc[L.END:].notna().all())
    rs = L.rstar(c)
    same = set(rs) == set(c["rules"]["rstar"]) and rs["hlw_one_sided"] == rs["hlw_two_sided"]
    assert same


def test_policy_and_bench_schema(c):
    need("fred_other", "UNRATE.json")
    pol = L.policy(c)
    sim = D.simulated_inputs(np.random.default_rng(0))
    assert set(pol) == set(sim["policy"]) and set(pol["rstar"]) == set(sim["policy"]["rstar"])
    b = L.bench(c)
    finite = all(np.isfinite(v) for v in b.values())
    assert set(b) == set(sim["bench"]) and finite


def test_z1_schema_and_config_line(c):
    need("fed_z1", "z1_csv_files.zip")
    w = L.z1_series(c)
    assert w.name == c["z1"]["series"] == "LM153064475.Q"
    assert str(w.index.min()) == "1945Q4" and str(w.index.max()) == "2026Q2"
    z = L.z1(c)
    sim = D.simulated_inputs(np.random.default_rng(0))
    finite = all(np.isfinite(v) for v in z.values())
    assert set(z) == set(sim["z1"]) and finite


def test_bench_cum_gap_formula_on_planted_series(c, tmp_path, monkeypatch):
    """Sum over 2009Q1-2015Q4 of 100 (GDPC1 - GDPPOT) / GDPPOT, on planted series (a 2% gap)."""
    raw, log = tmp_path / "raw", tmp_path / "prov.jsonl"
    monkeypatch.setattr(io, "paths", lambda: {"raw": raw})
    monkeypatch.setattr(io, "PROVENANCE_LOG", log)
    q = pd.period_range("2005Q1", "2020Q4", freq="Q")
    for src, sid, rt, v in (("fred_bea", "GDPC1", L.CUTOFF["bea_release"], 98.0),
                            ("fred_other", "GDPPOT", L.CUTOFF["pre_tag_day"], 100.0)):
        f = raw / src / L.PULL / f"{sid}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"realtime_start": rt, "realtime_end": rt, "observations": [
            {"date": str(p.start_time.date()), "value": str(v)} for p in q]}))
        io.record_pull(src, "u", f, log=log)
    assert abs(L.bench_cum_gap(c) - 28 * (-2.0)) < 1e-9


def test_jst_file_is_r6(c):
    need("jst_macrohistory", L.JST_FILE)
    d = L.read_jst(c)
    assert d.groupby("country").size().eq(151).all()


def test_equity_level_breaks_at_gaps():
    """Cumulated within runs of capital gains; a gap starts a new run from level 1."""
    g = np.array([0.1, -0.5, np.nan, 0.2, 0.0])
    lp = L.equity_log_level(np.arange(5), g)
    np.testing.assert_allclose(lp[[0, 1]], [np.log(1.1), np.log(1.1) + np.log(0.5)])
    assert np.isnan(lp[2])
    np.testing.assert_allclose(lp[[3, 4]], [np.log(1.2), np.log(1.2)])
    np.testing.assert_allclose(L.equity_log_level(np.arange(5)[::-1], g[::-1])[::-1], lp)


def test_jst_panel_schema_and_missingness(c):
    need("jst_macrohistory", L.JST_FILE)
    p = L.jst_panel(c)
    sim = D.simulated_inputs(np.random.default_rng(0))["jst_panel"]
    assert set(p.columns) == set(sim.columns)
    assert len(p) == 18 * 151 and p.country.nunique() == 18
    num = p.drop(columns=["country", "year"])
    no_inf = bool((~np.isinf(num.to_numpy(dtype=float))).all())
    assert no_inf
    # R6 has no equity data for Canada and Ireland: the general exclusion rule of the JST block
    # (no equity price observation) removes exactly these two (author decision 2026-10-26)
    from roomtocut.analysis import jst as J
    assert set(J.countries_without_prices(p, "logp_eq")) == {"Canada", "Ireland"}
    assert set(J.countries_without_prices(p, "logp_hp")) == set()
    assert set(p.groupby("country").y.count().loc[lambda s: s == 0].index) == set()


# --- all inputs ------------------------------------------------------------------------------

def test_load_real_returns_every_input_with_the_dry_run_types(c):
    need("fred_bea", "GDP.json")
    inp = L.load_real(c)
    sim = D.simulated_inputs(np.random.default_rng(0))
    assert set(inp) == set(L.INPUT_KEYS) == set(sim) - {"jst_ind_dryrun"}
    for k in inp:
        assert type(inp[k]) is type(sim[k]) or (inp[k] is None and sim[k] is None), k
    assert inp["end"] == "2026Q2" and inp["frbus_start"] == "2026Q3" and inp["scenario_probs"] is None
