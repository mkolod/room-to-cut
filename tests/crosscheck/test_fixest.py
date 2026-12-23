"""Cross-check: the local projection (numpy, jst) against R fixest, the reference
(ES rule R6): the h = 5 primary contrast (delta + gHi) - gLo (decided 2026-10-25) as a linear
combination of the estimated coefficients, with its country-clustered SE from the full covariance,
and the secondary contrast gHi - gLo."""
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import jst as J

ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    os.environ.get("CI") == "true" or shutil.which("Rscript") is None,
    reason="needs the build machine's R and renv library",
)


@pytest.fixture(scope="module")
def r():
    import rpy2.robjects as ro
    ro.r(f'setwd("{ROOT}"); source("renv/activate.R")')
    if not ro.r('(requireNamespace("fixest", quietly = TRUE))')[0]:
        pytest.skip("R package fixest not installed (Rscript -e 'renv::restore()')")
    ro.r("suppressPackageStartupMessages(library(fixest))")
    return ro


def test_contrast_and_cluster_se_match_fixest(r):
    from rpy2.robjects import pandas2ri
    from rpy2.robjects.conversion import localconverter
    c = D.cfg()
    assert c["jst"]["lp"]["contrast"] == "including_delta"
    rng = np.random.default_rng(20261025)
    panel, ind, _ = D.simulate_jst(rng, 0.5, -3.0)
    est = J.lp_estimate(panel, ind, c["jst"], rng=rng, reps=99, checks=False, horizons=[5])
    r5 = est["by_h"][5]
    f = J.lp_frame(panel, ind, 5, c["jst"]["lp"], c["jst"]["included_periods"])
    y, X, names, k = J.design(f)              # estimated form: delta, eq_hi, eq_lo, ...
    d = pd.DataFrame(X[:, :k - 1], columns=names[:k - 1]).assign(dy=y, country=f.country.to_numpy())
    with localconverter(r.default_converter + pandas2ri.converter):
        r.globalenv["d"] = d
    fml = "dy ~ " + " + ".join(names[:k - 1]) + " | country"
    r.r(f"m <- feols({fml}, data = d, cluster = ~country)")
    # the linear combination and its SE from fixest's full clustered covariance
    r.r('L <- setNames(rep(0, length(coef(m))), names(coef(m)))')
    r.r('L1 <- L; L1[c("delta", "eq_hi")] <- 1; L1["eq_lo"] <- -1')
    r.r('L2 <- L; L2["eq_hi"] <- 1; L2["eq_lo"] <- -1')
    for lv, est_d, est_se in (("L1", r5["diff"], r5["se_diff"]),
                              ("L2", r5["secondary"]["diff"], r5["secondary"]["se_diff"])):
        np.testing.assert_allclose(r.r(f"sum({lv} * coef(m))")[0], est_d, rtol=1e-8)
        np.testing.assert_allclose(r.r(f"sqrt(drop(t({lv}) %*% vcov(m) %*% {lv}))")[0], est_se,
                                   rtol=1e-6)
