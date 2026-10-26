"""The needed cut, the room, the bound and the constraints (preregistration §§5-8).

Three model families answer H2-H4 on the same demand impulses (section 8):
  (a) Taylor-type rules (§5.2): transparent, model-free gap paths (multiplier one, inflation at
      target) or a model's no-bound paths;
  (b) FRB/US (§5.3): pyfrbus 1.1.1 in .venv-frbus, driven through frbus_worker.py;
  (c) a three-equation NK model with an occasionally binding bound (§5.4): econpizza (nonlinear
      perfect foresight), cross-checked with pydsge (piecewise linear) and with the analytical /
      stacked linear solution when the bound is off.

Units: rates and inflation in annualised percent; gaps in percent of potential; impulses in pp of
GDP (negative = fall in demand). Quarter 0 is the first quarter of the bust.
"""
from __future__ import annotations

import json
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

# --- room, needed cut, spells (§5.1, §6) -------------------------------------------------------


def room(i0: float, i_elb: float, tools: float = 0.0) -> float:
    """room = i0 - i_ELB + Delta_tools."""
    return i0 - i_elb + tools


def room_neutral(rstar: float, pi_star: float, i_elb: float, tools: float = 0.0) -> float:
    """Second definition (reported): r* + pi* - i_ELB (+ tools)."""
    return rstar + pi_star - i_elb + tools


def needed_cut(i0: float, iu: np.ndarray) -> float:
    """C = i0 - min_t i^u_t, from the policy-rate path with no lower bound."""
    return float(i0 - np.min(iu))


def spell(i: np.ndarray, floor: float, tol: float = 1e-6) -> tuple[int, int]:
    """Longest run of consecutive quarters with the policy rate at the floor (within tol).
    Returns (length, first quarter); (0, -1) if the rate never reaches the floor."""
    at = np.asarray(i) <= floor + tol
    best, start, run, s0 = 0, -1, 0, 0
    for t, a in enumerate(at):
        if a:
            if run == 0:
                s0 = t
            run += 1
            if run > best:
                best, start = run, s0
        else:
            run = 0
    return best, start


# --- (a) Taylor-type rules (§5.2) --------------------------------------------------------------

def rule_path(y: np.ndarray, pi: np.ndarray, rstar: float, pi_star: float, phi_y: float,
              lam: float, i_lag: float, pi_coef: float = 0.5,
              floor: float | None = None) -> np.ndarray:
    """i^rule_t = r* + pi_t + pi_coef (pi_t - pi*) + phi_y y_t;
    i_t = lam i_{t-1} + (1 - lam) i^rule_t, floored at `floor` (the floored rate feeds the lag, as
    rff(-1) does in FRB/US). i_lag is the rate in the quarter before the bust (i0)."""
    out = np.empty(len(y))
    prev = i_lag
    for t in range(len(y)):
        ir = rstar + pi[t] + pi_coef * (pi[t] - pi_star) + phi_y * y[t]
        it = lam * prev + (1 - lam) * ir
        if floor is not None:
            it = max(it, floor)
        out[t] = it
        prev = it
    return out


def model_free_paths(impulse: np.ndarray, pi_star: float, mult: float = 1.0):
    """§5.2 (i): y_t = multiplier x impulse_t, inflation at target."""
    return mult * np.asarray(impulse), np.full(len(impulse), pi_star)


# --- H2 (§2) and bands (§10) -------------------------------------------------------------------

def wquantile(x: np.ndarray, w: np.ndarray, qs) -> np.ndarray:
    """Weighted quantiles (inverse of the weighted empirical CDF, midpoint convention)."""
    x, w = np.asarray(x, float), np.asarray(w, float)
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(qs, cw, x)


def h2_decision(G: np.ndarray, w: np.ndarray, delta2: float, thr: float) -> dict:
    """P_bind = weighted share with G > 0; P_room = weighted share with G < -Delta2.
    Bound binds in most busts if P_bind >= thr; room suffices if P_room >= thr; else split."""
    G, w = np.asarray(G, float), np.asarray(w, float)
    w = w / w.sum()
    pb, pr = float(w[G > 0].sum()), float(w[G < -delta2].sum())
    v = ("bound binds in most busts" if pb >= thr else
         "room suffices by a practical margin" if pr >= thr else "inconclusive (split)")
    return {"P_bind": pb, "P_room": pr, "verdict": v}


def band_decision(lo: float, hi: float, delta: float, pos: str, neg: str) -> str:
    """§2: band excludes zero -> pos/neg by sign; inside (-delta, delta) -> no practical
    difference; else inconclusive."""
    if lo > 0:
        return pos
    if hi < 0:
        return neg
    if -delta < lo and hi < delta:
        return "no difference of practical size"
    return "inconclusive"


def band(x: np.ndarray, w: np.ndarray, q=(0.05, 0.95)) -> dict:
    lo, hi = wquantile(x, w, list(q))
    w = np.asarray(w, float) / np.sum(w)
    return {"lo": float(lo), "hi": float(hi), "median": float(wquantile(x, w, [0.5])[0]),
            "share_pos": float(w[np.asarray(x) > 0].sum()),
            "share_neg": float(w[np.asarray(x) < 0].sum())}


def common_verdict(by_model: dict) -> str:
    """§2 Models: the common verdict when all families agree, else 'inconclusive: the traditions
    disagree'. Families marked not applicable are left out."""
    v = {m: x for m, x in by_model.items() if x != "not applicable"}
    if not v:
        return "not applicable"
    s = set(v.values())
    return s.pop() if len(s) == 1 else "inconclusive: the traditions disagree"


# --- H3 and H4 per run (§6, §7) ----------------------------------------------------------------

def h3_run(i_bound: np.ndarray, gap_bound: np.ndarray, gap_nobound: np.ndarray, floor: float,
           u_gap_bound: np.ndarray | None = None, window: str = "spell") -> dict:
    """Q = longest spell at the floor; cumulative gaps over the spell (window = "spell") or the
    whole horizon (window = "horizon"): total, and the cost of the bound (bound minus no-bound)."""
    Q, s0 = spell(i_bound, floor)
    if Q == 0:
        return {"Q": 0, "binds": False}
    sl = slice(s0, s0 + Q) if window == "spell" else slice(0, len(i_bound))
    out = {"Q": Q, "binds": True, "start": s0,
           "cum_gap": float(np.sum(gap_bound[sl])),
           "cum_gap_cost": float(np.sum(gap_bound[sl]) - np.sum(gap_nobound[sl]))}
    if u_gap_bound is not None:
        out["cum_u_gap"] = float(np.sum(u_gap_bound[sl]))
    return out


def cum_loss(gap: np.ndarray) -> float:
    """Cumulative output loss over the horizon (minus the sum of the gap), for H4 log ratios."""
    return float(-np.sum(gap))


def log_ratio(loss_c: float, loss_u: float) -> float:
    """H4: log(loss with the constraint / loss without); NaN unless both losses are positive."""
    return float(np.log(loss_c / loss_u)) if loss_c > 0 and loss_u > 0 else float("nan")


# --- fiscal (§7.3) and H4b fiscal space (§7.2) -------------------------------------------------

def fiscal_path(size: float, quarters: int, lag: int, nq: int, cap: str | None = None) -> np.ndarray:
    """Federal purchases stimulus, pp of GDP: `size` for `quarters` quarters from quarter `lag`.
    cap = "half": half the size; "withdrawn_after_4": withdrawn after four quarters."""
    p = np.zeros(nq)
    s = size * (0.5 if cap == "half" else 1.0)
    n = 4 if cap == "withdrawn_after_4" else quarters
    p[lag:lag + n] = s
    return p


def fiscal_rules(cost_gap: float, size: float, quarters: int, mults: list[float]) -> list[dict]:
    """§7.3, rules-based: with multiplier k, stimulus S pp for n quarters fills k S n of the
    bound-induced cumulative gap |cost_gap| (pp-quarters); share filled and the stimulus needed to
    fill it all."""
    out = []
    for k in mults:
        filled = k * size * quarters
        out.append({"multiplier": k, "share_filled": filled / abs(cost_gap) if cost_gap else np.nan,
                    "stimulus_needed_pp": abs(cost_gap) / (k * quarters)})
    return out


# --- [outside input] weights (§3) ----------------------------------------------------------------------

def nearest_bins(values: list[float]) -> np.ndarray:
    """Boundaries at midpoints between adjacent sorted grid values; outer cells take the tails."""
    v = np.sort(np.asarray(values, float))
    return (v[1:] + v[:-1]) / 2


def scenario_weights(cells: list[dict], scenario_probs: dict | None) -> np.ndarray:
    """Cell weights. scenario_probs None: equal. Otherwise scenario_probs = {"draws": DataFrame with any of the columns
    R, speed, d, w}: each draw falls in the region nearest to one grid value on each reported
    dimension; a cell's weight is the share of draws in its region times equal weights over
    unreported dimensions. Weights sum to one."""
    n = len(cells)
    if scenario_probs is None:
        return np.full(n, 1.0 / n)
    draws = scenario_probs["draws"]
    dims = [d for d in ("R", "speed", "d", "w") if d in draws.columns]
    grid = {d: sorted({c[d] for c in cells}) for d in ("R", "speed", "d", "w")}
    idx = {}
    for d in dims:
        b = nearest_bins(grid[d])
        idx[d] = np.searchsorted(b, draws[d].to_numpy(float), side="right")
    keys = list(zip(*[idx[d] for d in dims])) if dims else []
    from collections import Counter
    cnt = Counter(keys)
    tot = len(draws)
    w = np.zeros(n)
    for i, c in enumerate(cells):
        k = tuple(grid[d].index(c[d]) for d in dims)
        un = np.prod([len(grid[d]) for d in grid if d not in dims])
        w[i] = cnt.get(k, 0) / tot / un
    return w / w.sum()


# --- (b) FRB/US (§5.3) -------------------------------------------------------------------------

def exante_ebfi(e: np.ndarray, c: dict) -> np.ndarray:
    """Ex-ante add-factor on the ebfi equation (dlog form, error correction to qebfi and two own
    lags, weight 1 - y5 on them) that moves log ebfi by e_t if every other right-hand-side variable
    stayed at baseline: aerr_t = De_t - (1 - y5)(-y1 e_{t-1} + y2 De_{t-1} + y3 De_{t-2})."""
    e = np.concatenate([np.zeros(3), np.asarray(e, float)])
    out = []
    for t in range(3, len(e)):
        own = (-c["y_ebfi_1"] * e[t - 1] + c["y_ebfi_2"] * (e[t - 1] - e[t - 2])
               + c["y_ebfi_3"] * (e[t - 2] - e[t - 3]))
        out.append((e[t] - e[t - 1]) - (1 - c["y_ebfi_5"]) * own)
    return np.array(out)


def exante_egfe(e: np.ndarray, c: dict) -> np.ndarray:
    """Ex-ante add-factor on egfe: aerr_t = De_t - (y2 e_{t-1} + y3 De_{t-1} + y4 De_{t-2})."""
    e = np.concatenate([np.zeros(3), np.asarray(e, float)])
    out = []
    for t in range(3, len(e)):
        own = (c["y_egfe_2"] * e[t - 1] + c["y_egfe_3"] * (e[t - 1] - e[t - 2])
               + c["y_egfe_4"] * (e[t - 2] - e[t - 3]))
        out.append((e[t] - e[t - 1]) - own)
    return np.array(out)


def exante_ar1(x: np.ndarray, rho: float) -> np.ndarray:
    """Ex-ante add-factor for x_t = rho x_{t-1} + ... (rg10p: y4, rbbbp: y3): aerr = x_t - rho x_{t-1}."""
    x = np.asarray(x, float)
    return x - rho * np.concatenate([[0.0], x[:-1]])


def share_to_log(imp_pp: np.ndarray, gdp_n: np.ndarray, var_n: np.ndarray) -> np.ndarray:
    """Target log deviation of a spending variable for an impulse in pp of GDP:
    e = log(1 + imp/100 x GDP / X) on the nominal baseline."""
    return np.log1p(np.asarray(imp_pp) / 100 * np.asarray(gdp_n) / np.asarray(var_n))


FRBUS_COEFFS = ["y_ebfi_1", "y_ebfi_2", "y_ebfi_3", "y_ebfi_5", "y_egfe_2", "y_egfe_3",
                "y_egfe_4", "y_rg10p_4", "y_rbbbp_3", "y_rffintay_3", "y_rffintay_2"]
FRBUS_OUT = ["rff", "xgap2", "lur", "lurnat", "picxfe", "ptr", "rg10"]
FRBUS_OUT_CEMP = FRBUS_OUT + ["cemp_k", "pitarg"]
FRBUS_BASE = ["rff", "xgdpn", "ebfin", "egfen", "xgap2", "lur", "lurnat", "picxfe", "ptr"]


class FrbusDriver:
    """Pool of FRB/US worker subprocesses (.venv-frbus), one thread per worker."""

    def __init__(self, root: Path, n_workers: int = 1, python: str | None = None):
        self.root = Path(root)
        self.python = python or str(self.root / ".venv-frbus" / "bin" / "python")
        self.worker = str(Path(__file__).with_name("frbus_worker.py"))
        self.model = str(self.root / "models" / "frbus" / "pyfrbus" / "models" / "model.xml")
        self.data = str(self.root / "models" / "frbus" / "data_only_package" / "LONGBASE.TXT")
        self.procs = [self._spawn() for _ in range(n_workers)]
        self.locks = [threading.Lock() for _ in self.procs]

    @staticmethod
    def available(root: Path) -> bool:
        r = Path(root)
        return ((r / ".venv-frbus" / "bin" / "python").exists()
                and (r / "models" / "frbus" / "data_only_package" / "LONGBASE.TXT").exists())

    def _spawn(self):
        return subprocess.Popen([self.python, self.worker, self.model, self.data],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                bufsize=1)

    def ask(self, job: dict, k: int = 0) -> dict:
        with self.locks[k]:
            p = self.procs[k]
            p.stdin.write(json.dumps(job, default=float) + "\n")
            p.stdin.flush()
            out = json.loads(p.stdout.readline())
        if not out.get("ok"):
            raise RuntimeError(f"FRB/US worker: {out.get('error')}")
        return out

    def map(self, jobs: list[dict]) -> list[dict]:
        """Solve jobs in parallel; jobs are dealt to workers in contiguous chunks so that each
        worker's model and baseline caches are reused."""
        n = len(self.procs)
        chunks = [list(range(len(jobs)))[k::n] for k in range(n)]
        res: list = [None] * len(jobs)

        def run(k):
            for j in chunks[k]:
                res[j] = self.ask(jobs[j], k)
        with ThreadPoolExecutor(n) as ex:
            list(ex.map(run, range(n)))
        return res

    def close(self):
        for p in self.procs:
            try:
                p.stdin.close()
                p.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                p.kill()

    def coeffs(self) -> dict:
        return self.ask({"op": "coeffs", "names": FRBUS_COEFFS})["coeffs"]

    def baseline(self, key: dict) -> dict:
        b = self.ask({"op": "baseline", "key": key, "vars": FRBUS_BASE})
        return {k: np.array(v) for k, v in b["base"].items()} | {"lag": b["lag"]}


def frbus_key(cfg: dict, start: str, rule: str = "dmpintay", mce: str | None = None,
              learn: dict | None = None) -> dict:
    """Solve window and configuration. learn: H4a adaptive long-run expectations,
    ptr_t = ptr_{t-1} + g_t (picxfe_{t-1} - ptr_{t-1}), with g_t = 1/cemp_k_t:
      constant  g_t = gain;
      cemp      cemp_k_t = cemp_k_{t-1} + 1 if |ptr_{t-1} - pitarg_{t-1}| <= thr, else 1/gbar
                (Carvalho et al. 2023; cemp_threshold), cemp_k = 1/gbar before the start."""
    k = {"start": start, "nq": int(cfg["frbus"]["horizon_quarters"]), "switches": {rule: 1},
         "fiscal": cfg["frbus"]["fiscal_switches"], "mce": mce}
    if learn is not None:
        lp = learning_pars(learn)
        if learn["rule"] == "constant":
            k["replace"] = {"ptr": f"ptr = ptr(-1) + {lp['gconst']!r}*(picxfe(-1) - ptr(-1))"}
        else:
            # indicator of |gap| <= thr; pyfrbus 1.1.1's ind_ltezero fails in the numeric solver
            # (NameError: Piecewise), so a ramp of width 1e-8 pp is used, an exact switch
            # outside (thr - 1e-8, thr)
            ind = f"min(1, max(0, 1e8*({lp['thr']!r} - abs(ptr(-1) - pitarg(-1)))))"
            k["replace"] = {
                "cemp_k": f"cemp_k = {ind}*(cemp_k(-1) + 1) + (1 - {ind})*{1 / lp['gbar']!r}",
                "ptr": "ptr = ptr(-1) + (picxfe(-1) - ptr(-1))/cemp_k"}
            k["new_series"] = {"cemp_k": {"before": 1 / lp["gbar"], "step": 1.0}}
    return k


def frbus_job(key: dict, base: dict, coefs: dict, *, invest_pp=None, drawdown=None,
              spread=None, tp=None, fiscal_pp=None, rffmin: float = -100.0,
              lag_add: dict | None = None) -> dict:
    """One solve: ex-ante add-factors for the investment impulse (ebfi), the equity drawdown
    (wpsn, log(1 - d_t)), the corporate spread (rbbbp), the term premium (rg10p, pp) and federal
    purchases (egfe)."""
    aerr = {}
    if invest_pp is not None and np.any(invest_pp):
        aerr["ebfi_aerr"] = exante_ebfi(share_to_log(invest_pp, base["xgdpn"], base["ebfin"]),
                                        coefs).tolist()
    if drawdown is not None and np.any(drawdown):
        aerr["wpsn_aerr"] = np.log1p(-np.asarray(drawdown)).tolist()
    if spread is not None and np.any(spread):
        aerr["rbbbp_aerr"] = exante_ar1(spread, coefs["y_rbbbp_3"]).tolist()
    if tp is not None and np.any(tp):
        aerr["rg10p_aerr"] = exante_ar1(tp, coefs["y_rg10p_4"]).tolist()
    if fiscal_pp is not None and np.any(fiscal_pp):
        aerr["egfe_aerr"] = exante_egfe(share_to_log(fiscal_pp, base["xgdpn"], base["egfen"]),
                                        coefs).tolist()
    j = {"op": "solve", "key": key, "rffmin": rffmin, "aerr": aerr, "vars": FRBUS_OUT}
    if lag_add:
        j["lag_add"] = lag_add
    return j


def frbus_paths(sim: dict, base: dict, shift: float) -> dict:
    """Policy rate re-centred at i0 (constant shift), gap, unemployment gap, inflation."""
    s = {k: np.asarray(v) for k, v in sim["sim"].items()}
    return {"i": s["rff"] + shift, "gap": s["xgap2"], "u_gap": s["lur"] - s["lurnat"],
            "pi": s["picxfe"], "gap_dev": s["xgap2"] - base["xgap2"]}


def credit_basis_fit(responses: np.ndarray, target_annual: np.ndarray) -> np.ndarray:
    """§5.3: least-squares weights a on the basis impulses (one per year, 1 pp of GDP in each
    quarter of year k) so that the no-bound annual-mean output-gap response in years 1-5 matches
    the JST credit term. responses: 5 x K matrix (year x basis)."""
    a, *_ = np.linalg.lstsq(responses, np.asarray(target_annual, float), rcond=None)
    return a


def basis_impulses(nq: int, years: int = 5) -> np.ndarray:
    B = np.zeros((years, nq))
    for k in range(years):
        B[k, 4 * k:4 * k + 4] = 1.0
    return B


def annual_means(path: np.ndarray, years: int = 5) -> np.ndarray:
    return np.array([np.mean(path[4 * k:4 * k + 4]) for k in range(years)])


def credit_target_annual(w: float, s: float, bh: np.ndarray, bl: np.ndarray) -> np.ndarray:
    """Delta y^credit_h = w s (beta^high_h - beta^low_h), h = 1..5 (pp of GDP)."""
    return w * s * (np.asarray(bh) - np.asarray(bl))


# --- (c) NK model (§5.4) -----------------------------------------------------------------------

def nk_kappa(c: dict) -> float:
    """Gali (2015, ch. 3): kappa = lambda (sigma + (varphi + alpha) / (1 - alpha)),
    lambda = (1 - theta)(1 - beta theta) / theta x Theta, Theta = (1 - alpha) / (1 - alpha + alpha
    epsilon). Quarterly slope on quarterly inflation."""
    th = (1 - c["alpha"]) / (1 - c["alpha"] + c["alpha"] * c["epsilon"])
    lam = (1 - c["theta"]) * (1 - c["beta"] * c["theta"]) / c["theta"] * th
    return lam * (c["sigma"] + (c["varphi"] + c["alpha"]) / (1 - c["alpha"]))


NK_PARAMS = ["beta", "sigma", "kappa4", "rho_i", "phi_pi", "phi_y", "lb", "learn", "cemp",
             "gconst", "gbar", "thr", "rho_u", "w_sp"]


# --- H4a learning rule (§7.1) ------------------------------------------------------------------

def cemp_threshold(learn: dict) -> float:
    """Switching threshold on the long-run belief gap |ell| (annualised pp), from Carvalho, Eusepi,
    Moench & Preston (2023; CAMA WP 25/2020 eqs. 14-16 and Table 1; CEPR DP13900 v3 eqs. 13-15 and
    Table 1): the constant gain is used when |(1 - gamma)(Gamma - 1) pibar| > theta_bar sigma_eta,
    sigma_eta = sqrt(sigma_eps^2 + sigma_mu^2). pibar is in their model's quarterly units, so the
    annualised threshold is scale x theta_bar sigma_eta / |(1 - gamma)(Gamma - 1)| (scale = 4),
    about 0.45 pp at the posterior means; their text puts the switch at drifts outside 2% < pi* +
    pibar < 3% (CAMA p. 17)."""
    s_eta = float(np.hypot(learn["sigma_eps"], learn["sigma_mu"]))
    return float(learn["scale_to_annual"] * learn["theta_bar"] * s_eta
                 / abs((1 - learn["gamma"]) * (learn["Gamma"] - 1)))


def learning_pars(learn: dict | None) -> dict:
    """NK parameters for a learning rule: None = anchored (no learning); {"rule": "constant",
    "gain": g}; {"rule": "cemp", ...} the endogenous switching gain. g0 is the gain in the quarter
    before the start: the constant gain itself (CEMP give no fixed k0; their decreasing gain restarts
    at the constant gain after a switch, CAMA p. 33)."""
    if learn is None:
        return {"learn": 0.0, "cemp": 0.0, "gconst": 0.0, "gbar": 0.0, "thr": 0.0, "g0": 0.0}
    if learn["rule"] == "constant":
        g = float(learn["gain"])
        return {"learn": 1.0, "cemp": 0.0, "gconst": g, "gbar": g, "thr": 0.0, "g0": g}
    if learn["rule"] == "cemp":
        gb = float(learn["gbar"])
        return {"learn": 1.0, "cemp": 1.0, "gconst": 0.0, "gbar": gb,
                "thr": cemp_threshold(learn), "g0": gb}
    raise ValueError(f"unknown learning rule {learn['rule']}")


def cemp_gain_path(ell: np.ndarray, gbar: float, thr: float, g0: float) -> np.ndarray:
    """CEMP gain law on a given path of the belief gap: k_t = k_{t-1} + 1 if |ell_{t-1}| <= thr
    (decreasing gain), k_t = 1/gbar otherwise (constant gain), gain g_t = 1/k_t; ell_{-1} = ell[0]
    shifted: ell is indexed from the quarter before the start (ell[0] = ell_{-1}). Returns g_0 ..
    g_{n-2}. Reference implementation for the tests of the NK and FRB/US versions."""
    g, out = g0, []
    for t in range(1, len(ell)):
        g = gbar if abs(ell[t - 1]) > thr else g / (1 + g)
        out.append(g)
    return np.array(out)


def nk_equations() -> tuple[list[str], list[str]]:
    """The NK model in deviations from the steady state (i_ss = r* + pi*), annualised rates and
    inflation:
      Pi = beta Pi' + kappa4 x + (1 - beta) ell                    (Phillips curve)
      x  = x' - (i + tp + w_sp sp - Pi' - u) / (4 sigma) + (d - d')
                                                    (IS; d = spending share; sp = corporate
                                                    spread with Curdia-Woodford weight w_sp = 0.5)
      iu = rho_i i(-1) + (1 - rho_i)(phi_pi Pi + phi_y x)          (inertial Taylor rule)
      i  = max(lb, iu)                                             (the bound, lb = floor - i_ss)
      ell = ell(-1) + learn g (Pi(-1) - ell(-1))                   (H4a learning; learn 0 = anchored)
      g  = cemp [gbar if |ell(-1)| > thr else g(-1)/(1 + g(-1))] + (1 - cemp) gconst
                                                                   (CEMP 2023 switching gain)
      u  = rho_u u(-1) + e_u                                       (natural-rate shock, check 6)
      d  = e_d,  tp = e_tp,  sp = e_sp                             (exogenous paths)
    The demand and term-premium paths enter as shock series known in full at quarter 0 (perfect
    foresight), through econpizza's stacking Newton solver (see NKModel._stack)."""
    eqs = ["Pi = beta*PiPrime + kappa4*x + (1-beta)*ell",
           "x = xPrime - (i + tp + w_sp*sp - PiPrime - u)/(4*sigma) + (d - dPrime)",
           "iu = rho_i*iLag + (1-rho_i)*(phi_pi*Pi + phi_y*x)",
           "i = maximum(lb, iu)",
           "ell = ellLag + learn*g*(PiLag - ellLag)",
           "g = cemp*where(abs(ellLag) > thr, gbar, gLag/(1 + gLag)) + (1 - cemp)*gconst",
           "u = rho_u*uLag + e_u",
           "d = e_d",
           "tp = e_tp",
           "sp = e_sp"]
    return ["Pi", "x", "iu", "i", "ell", "g", "u", "d", "tp", "sp"], eqs


class NKModel:
    """econpizza solution of the NK model. Parameters that change (lb, gain, rho_i) are passed as
    pars (econpizza recompiles when they change, so callers group runs by parameter set)."""

    SHOCKS = ("e_u", "e_d", "e_tp", "e_sp")

    def __init__(self, cfg_nk: dict, nq: int):
        import logging

        import econpizza as ep
        logging.getLogger("jax._src.xla_bridge").setLevel(logging.ERROR)
        self.cfg, self.nq = cfg_nk, nq
        var, eqs = nk_equations()
        fv = {"beta": cfg_nk["beta"], "sigma": cfg_nk["sigma"], "kappa4": 4 * nk_kappa(cfg_nk),
              "rho_i": cfg_nk["inertia"], "phi_pi": cfg_nk["phi_pi"],
              "phi_y": cfg_nk["phi_y_annualised"], "lb": -100.0, "learn": 0.0, "cemp": 0.0,
              "gconst": 0.0, "gbar": 0.0, "thr": 0.0,
              "rho_u": cfg_nk["textbook_shock"]["rho"], "w_sp": cfg_nk["spread_weight"]}
        fv.update({v: 0.0 for v in var})
        self.m = ep.load({"name": "nk", "variables": var, "parameters": NK_PARAMS,
                          "shocks": list(self.SHOCKS), "definitions": "from jax.numpy import maximum, where, abs",
                          "equations": eqs, "steady_state": {"fixed_values": fv}}, verbose=False)
        self.m.solve_stst(verbose=False)
        self.var = list(self.m["variables"])
        self.ix = {v: k for k, v in enumerate(self.var)}
        self.base_pars = dict(self.m["pars"])

    def pars(self, **kw) -> dict:
        p = dict(self.base_pars)
        p.update({k: float(v) for k, v in kw.items()})
        return p

    def _stack(self, init: np.ndarray, pars: dict, shocks: np.ndarray, horizon: int, tol: float):
        """econpizza 0.6.10's find_path for representative-agent models (solvers/stacking.py),
        with the whole shock series passed instead of a quarter-0 shock only: the same compiled
        model functions and the same Newton solver (newton_for_tridiag_jac), with the iteration
        limit nk.maxit (200 since the author decision of 2026-10-26; econpizza's default is 30)."""
        import jax
        import jax.numpy as jnp
        from econpizza.parser import d2jnp
        from econpizza.parser.checks import check_if_compiled
        from econpizza.solvers.stacking import write_cache
        from econpizza.utilities.newton import newton_for_tridiag_jac
        from grgrjax import val_and_jacrev
        m = self.m
        nvars = len(m["var_names"])
        stst = d2jnp(m["stst"])
        jp = d2jnp(pars)
        x = (jnp.ones((horizon + 1, nvars)) * stst).at[0].set(jnp.array(init))
        if not check_if_compiled(m, horizon, jp, stst) or not m["context"].get("jav_func"):
            jav = val_and_jacrev(m["context"]["func_eqns"], (0, 1, 2))
            m["context"]["jav_func"] = jax.tree_util.Partial(
                jav, pars=jp, XSS=stst, distributions=[], decisions_outputs=[])
            write_cache(m, horizon, jp, stst)
        xo, _, flag, mess = newton_for_tridiag_jac(m["context"]["jav_func"], nvars, horizon, x,
                                                   jnp.array(shocks), False, tol=tol,
                                                   maxit=int(self.cfg.get("maxit", 30)))
        if flag:
            raise RuntimeError(f"econpizza stacking failed: {mess}")
        return np.asarray(xo)

    def solve(self, d=None, tp=None, sp=None, lb: float = -100.0, i_lag_dev: float = 0.0,
              ell0: float = 0.0, learn: dict | None = None, rho_i: float | None = None,
              shock_u: float | None = None) -> dict:
        """Perfect-foresight path from quarter 0 (all paths known at the start of the bust).
        learn: None (anchored), a constant gain or the CEMP switching rule (learning_pars)."""
        H = int(self.cfg["pf_horizon"])
        sh = np.zeros((H - 1, len(self.SHOCKS)))
        for k, path in ((1, d), (2, tp), (3, sp)):
            if path is not None:
                p = np.asarray(path, float)[: H - 1]
                sh[:len(p), k] = p
        if shock_u is not None:
            sh[0, 0] = shock_u
        init = np.zeros(len(self.var))
        init[self.ix["i"]] = i_lag_dev
        init[self.ix["ell"]] = ell0
        lp = learning_pars(learn)
        init[self.ix["g"]] = lp.pop("g0")
        kw = {"lb": lb, **lp}
        if rho_i is not None:
            kw["rho_i"] = rho_i
        x = self._stack(init, self.pars(**kw), sh, H, float(self.cfg["tol"]))[1:self.nq + 1]
        return {"i": x[:, self.ix["i"]], "iu": x[:, self.ix["iu"]], "gap": x[:, self.ix["x"]],
                "pi": x[:, self.ix["Pi"]], "ell": x[:, self.ix["ell"]], "g": x[:, self.ix["g"]]}


def nk_linear(c: dict, d: np.ndarray, tp: np.ndarray | None = None, i_lag_dev: float = 0.0,
              rho_i: float | None = None, T: int = 200, u: np.ndarray | None = None,
              sp: np.ndarray | None = None) -> dict:
    """The analytical linear solution of the NK model without the bound (ell = 0): the stacked
    perfect-foresight system solved exactly, with zero terminal conditions at T."""
    k4, b, s = 4 * nk_kappa(c), c["beta"], c["sigma"]
    rho = c["inertia"] if rho_i is None else rho_i
    fp, fy = c["phi_pi"], c["phi_y_annualised"]
    dd = np.zeros(T + 1)
    dd[:len(d)] = d
    tt = np.zeros(T)
    if tp is not None:
        tt[:len(tp)] = tp
    uu = np.zeros(T)
    if u is not None:
        uu[:len(u)] = u
    if sp is not None:          # the spread enters like the term premium, with weight w_sp
        tt[:len(sp)] += c["spread_weight"] * np.asarray(sp)
    n = 3 * T                      # unknowns (x_t, pi_t, i_t)
    A = np.zeros((n, n))
    rhs = np.zeros(n)

    def X(t):
        return 3 * t

    def P(t):
        return 3 * t + 1

    def I(t):
        return 3 * t + 2
    for t in range(T):
        r = 3 * t
        A[r, P(t)] = 1
        A[r, X(t)] = -k4
        if t + 1 < T:
            A[r, P(t + 1)] = -b
        A[r + 1, X(t)] = 1
        A[r + 1, I(t)] = 1 / (4 * s)
        if t + 1 < T:
            A[r + 1, X(t + 1)] = -1
            A[r + 1, P(t + 1)] = -1 / (4 * s)
        rhs[r + 1] = dd[t] - dd[t + 1] - tt[t] / (4 * s) + uu[t] / (4 * s)
        A[r + 2, I(t)] = 1
        A[r + 2, P(t)] = -(1 - rho) * fp
        A[r + 2, X(t)] = -(1 - rho) * fy
        if t > 0:
            A[r + 2, I(t - 1)] = -rho
        else:
            rhs[r + 2] = rho * i_lag_dev
    z = np.linalg.solve(A, rhs)
    return {"gap": z[0::3], "pi": z[1::3], "i": z[2::3]}


def nk_textbook_closed_form(c: dict, rho_u: float, u0: float, T: int) -> dict:
    """Gali (2015, ch. 3) closed form, no inertia, AR(1) natural-rate shock u_t = rho_u^t u0:
    x = psi_x u, pi = psi_pi u with psi_pi = kappa4 psi_x / (1 - beta rho_u) and
    psi_x (1 - rho_u) + (phi_pi psi_pi + phi_y psi_x - rho_u psi_pi - 1) / (4 sigma) = 0."""
    k4, b, s = 4 * nk_kappa(c), c["beta"], c["sigma"]
    fp, fy = c["phi_pi"], c["phi_y_annualised"]
    a = k4 / (1 - b * rho_u)
    psi_x = 1 / (4 * s * (1 - rho_u) + fp * a + fy - rho_u * a)
    u = u0 * rho_u ** np.arange(T)
    return {"gap": psi_x * u, "pi": a * psi_x * u, "i": (fp * a + fy) * psi_x * u}


PYDSGE_YAML = """declarations:
  name: 'nk_pw'
  variables: [Pi, x, r, rn, u]
  constrained: [r]
  parameters: [beta, sigma, kappa4, phi_pi, phi_y, rho_u, sig_u, lb]
  shocks: [e_u]
  observables: [Infl]
  para_func: [x_bar]
equations:
  model:
    - Pi = beta*Pi(+1) + kappa4*x
    - x = x(+1) - (r - Pi(+1) - u)/(4*sigma)
    - u = rho_u*u(-1) + e_u
    - rn = phi_pi*Pi + phi_y*x
  constraint:
    - r = rn
  observables:
    Infl : Pi
calibration:
  parameters:
    beta: {beta}
    sigma: {sigma}
    kappa4: {kappa4}
    phi_pi: {phi_pi}
    phi_y: {phi_y}
    rho_u: {rho_u}
    sig_u: 1.0
    lb: {lb}
  parafunc:
    x_bar: lb
  covariances:
    e_u: sig_u
"""


def pydsge_textbook(c: dict, lb: float, shock: float, rho_u: float, T: int, workdir: Path) -> dict:
    """pydsge (piecewise linear OBC) on the textbook NK model (no inertia) with the bound, for the
    check-6 cross-check; returns the rate, gap and inflation paths from the shock quarter."""
    import pydsge
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    f = workdir / "nk_pw.yaml"
    f.write_text(PYDSGE_YAML.format(beta=c["beta"], sigma=c["sigma"], kappa4=4 * nk_kappa(c),
                                    phi_pi=c["phi_pi"], phi_y=c["phi_y_annualised"],
                                    rho_u=rho_u, lb=lb))
    m = pydsge.DSGE.read(str(f), verbose=False)
    X, _, _ = m.irfs(("e_u", shock, 0), T=T, verbose=False)
    return {"i": X["r"].to_numpy(), "gap": X["x"].to_numpy(), "pi": X["Pi"].to_numpy()}
