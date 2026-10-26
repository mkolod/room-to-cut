"""Run pinning (author decision 2026-10-26): the runner and the dry run pin themselves to
config mc.cpu_set with one thread per worker. The real-data runner is never run here: its main is
stopped right after the pinning call."""
import json
import os
import subprocess
import sys

import pytest

from roomtocut.analysis import cpu
from roomtocut.analysis import dryrun as D
from roomtocut.analysis import run as R


def test_cpu_set_within_the_core_limit():
    c = D.cfg()
    assert len(c["mc"]["cpu_set"]) == len(set(c["mc"]["cpu_set"])) <= c["mc"]["max_cores"] == 12
    assert c["mc"]["threads_per_worker"] == 1


@pytest.mark.skipif(not set(D.cfg()["mc"]["cpu_set"]) <= os.sched_getaffinity(0),
                    reason="the measured core set is not available on this machine")
def test_pin_applies_affinity_and_threads_in_a_child_process():
    code = ("import json, os; from roomtocut.analysis import cpu, dryrun as D; "
            "r = cpu.pin(D.cfg()); "
            "print(json.dumps({'aff': sorted(os.sched_getaffinity(0)), 'r': r, "
            "'env': {k: os.environ[k] for k in cpu.THREAD_ENV}}))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, env=os.environ.copy()).stdout
    res = json.loads(out)
    assert res["aff"] == sorted(D.cfg()["mc"]["cpu_set"]) == res["r"]["cores"]
    assert res["env"] == cpu.THREAD_ENV


def test_pin_refuses_too_many_cores():
    c = D.cfg()
    with pytest.raises(ValueError):
        cpu.pin({"mc": {**c["mc"], "cpu_set": list(range(13))}})


def test_runner_pins_before_anything_else(monkeypatch):
    calls = []

    def fake_pin(c):
        calls.append(sorted(c["mc"]["cpu_set"]))
        return {"cores": calls[-1], "threads_per_worker": 1}

    def stop():
        raise SystemExit("stopped after pinning")
    monkeypatch.setattr(R.cpu, "pin", fake_pin)
    monkeypatch.setattr(R, "check_frozen", stop)
    monkeypatch.setattr(sys, "argv", ["run"])
    with pytest.raises(SystemExit, match="stopped after pinning"):
        R.main()
    assert calls == [sorted(D.cfg()["mc"]["cpu_set"])]


def test_dry_run_pins(monkeypatch):
    calls = []

    def fake_pin(c):
        calls.append(1)
        raise SystemExit("stopped after pinning")
    monkeypatch.setattr(cpu, "pin", fake_pin)
    monkeypatch.setattr(sys, "argv", ["dryrun", "checks"])
    with pytest.raises(SystemExit, match="stopped after pinning"):
        D.main()
    assert calls == [1]
