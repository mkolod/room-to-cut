"""FRB/US worker, run inside .venv-frbus (pyfrbus 1.1.1 pins sympy 1.3; DT section 9).

Standalone on purpose: it imports only pyfrbus, pandas and the standard library, never roomtocut,
so it runs in the separate venv. The driver (roomtocut.analysis.policy.FrbusDriver) starts it as
a subprocess and talks JSON lines over stdin/stdout:

  {"op": "baseline", "key": {...config...}, "vars": [...]}
      -> {"ok": true, "base": {var: [path]}, "periods": [...]}
  {"op": "solve", "key": {...}, "rffmin": x, "aerr": {"ebfi_aerr": [path], ...},
   "set": {var: [path]}, "vars": [...]}
      -> {"ok": true, "sim": {var: [path]}, "seconds": s}
  {"op": "coeffs", "names": ["y_ebfi_1", ...]} -> {"ok": true, "coeffs": {...}}

"key" fixes the solve window and model configuration: start (e.g. "2040Q1"), nq (quarters),
policy switches ({"dmpintay": 1, ...}, every other monetary switch set to 0), fiscal switches,
mce (None for VAR expectations, or "mcap+wp" etc. for model-consistent expectations), replace
(equations swapped in or appended with Frbus.append_replace, e.g. adaptive ptr and the switching
gain for H4a) and new_series (data paths for appended endogenous variables). A solve job may also
carry lag_add ({var: x}: x added to the variable in the quarter before the start, e.g. the
starting gap of long-run expectations). The model and
the tracked baseline (init_trac) are cached per key. Paths are lists over the nq quarters.

Usage: .venv-frbus/bin/python frbus_worker.py <model.xml> <LONGBASE.TXT>
"""
from __future__ import annotations

import json
import sys
import time
import warnings

warnings.filterwarnings("ignore")

MON_SWITCHES = ["dmpex", "dmprr", "dmptay", "dmptlr", "dmpintay", "dmpalt", "dmpgen"]


def main() -> None:
    import numpy as np
    import pandas as pd
    from pyfrbus.frbus import Frbus
    from pyfrbus.load_data import load_data

    model_xml, longbase = sys.argv[1], sys.argv[2]
    data = load_data(longbase)
    models: dict = {}
    cache: dict = {}

    def get(key: dict):
        k = json.dumps(key, sort_keys=True)
        if k in cache:
            return cache[k]
        mce = key.get("mce")
        mk = json.dumps([mce, key.get("replace", {})], sort_keys=True)
        if mk not in models:
            fr = Frbus(model_xml, mce=mce) if mce else Frbus(model_xml)
            if key.get("replace"):
                fr.append_replace(key["replace"])
            models[mk] = fr
        fr = models[mk]
        start = pd.Period(key["start"], freq="Q")
        end = start + int(key["nq"]) - 1
        d = data.copy()
        for s in MON_SWITCHES:
            d.loc[start:end, s] = 0
        for s, v in key.get("switches", {}).items():
            d.loc[start:end, s] = v
        for s, v in key.get("fiscal", {"dfpdbt": 0, "dfpsrp": 1}).items():
            d.loc[start:end, s] = v
        # new endogenous series of appended equations (e.g. cemp_k, the H4a switching gain's
        # inverse): "before" up to the quarter before the start, then before + step x quarters
        # (the decreasing-gain path, which the equation reproduces when it does not switch)
        for col, spec in key.get("new_series", {}).items():
            d[col] = float(spec["before"])
            n = len(d.loc[start:end])
            d.loc[start:end, col] = float(spec["before"]) + float(spec["step"]) * (1 + np.arange(n))
        with_adds = fr.init_trac(start, end, d)
        cache[k] = (fr, start, end, with_adds)
        return cache[k]

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            job = json.loads(line)
            op = job["op"]
            if op == "coeffs":
                import xml.etree.ElementTree as ET
                root = ET.parse(model_xml).getroot()
                cf = {c.findtext("cf_name").replace("(", "_").replace(")", ""):
                      float(c.findtext("cf_value")) for c in root.iter("coeff")}
                out = {"ok": True, "coeffs": {n: cf[n] for n in job["names"]}}
            elif op == "baseline":
                fr, start, end, wa = get(job["key"])
                out = {"ok": True, "periods": [str(p) for p in wa.loc[start:end].index],
                       "base": {v: wa.loc[start:end, v].tolist() for v in job["vars"]},
                       "lag": {v: float(wa.loc[start - 1, v]) for v in job["vars"]}}
            elif op == "solve":
                t0 = time.time()
                fr, start, end, wa = get(job["key"])
                d = wa.copy()
                if job.get("rffmin") is not None:
                    # rff = max(rffrule, rffmin) + rff_aerr + rff_trac: the floor applies to rff
                    # itself, so the residuals are netted out of rffmin quarter by quarter
                    adj = sum(d.loc[start:end, col].to_numpy() for col in ("rff_aerr", "rff_trac")
                              if col in d.columns)
                    d.loc[start:end, "rffmin"] = float(job["rffmin"]) - adj
                for col, path in job.get("aerr", {}).items():
                    d.loc[start:end, col] = d.loc[start:end, col].to_numpy() + path
                for col, v in job.get("lag_add", {}).items():
                    d.loc[start - 1, col] = d.loc[start - 1, col] + float(v)
                for col, path in job.get("set", {}).items():
                    d.loc[start:end, col] = path
                sim = fr.solve(start, end, d)
                out = {"ok": True, "seconds": time.time() - t0,
                       "sim": {v: sim.loc[start:end, v].tolist() for v in job["vars"]}}
            else:
                out = {"ok": False, "error": f"unknown op {op}"}
        except Exception as e:  # noqa: BLE001 - any solver error is sent back to the driver
            out = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
