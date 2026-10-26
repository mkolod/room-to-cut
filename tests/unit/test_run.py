"""Freeze guard (src/roomtocut/analysis/run.py, analysis.load)."""
import subprocess
from pathlib import Path

import pytest

from roomtocut.analysis import analysis as A
from roomtocut.analysis import run as R
from roomtocut.utils import io


def test_tag_not_yet_created():
    """Fails once prereg-v1 exists; delete this test at the freeze."""
    assert not A.frozen()


def test_real_inputs_refused_before_freeze():
    with pytest.raises(ValueError):
        A.load(A.cfg(), real=False)
    with pytest.raises(PermissionError):
        A.load(A.cfg(), real=True)


def test_runner_refuses_before_freeze():
    with pytest.raises(SystemExit, match="not frozen"):
        R.check_frozen()


def test_frozen_paths_cover_every_module_and_exist():
    mods = {str(p.relative_to(io.ROOT)) for p in (io.ROOT / "src" / "roomtocut").rglob("[!_]*.py")}
    assert mods <= set(R.FROZEN_PATHS)
    for p in R.FROZEN_PATHS:
        assert (io.ROOT / p).exists(), p


def test_runner_refuses_on_diff_and_config_hash(tmp_path, monkeypatch):
    """In a throwaway clone: tag, then change the config -> the runner refuses."""
    repo = tmp_path / "r"
    subprocess.run(["git", "clone", "-q", str(io.ROOT), str(repo)], check=True)
    for p in R.FROZEN_PATHS + ["decision_log.md"]:
        src, dst = io.ROOT / p, repo / p
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    g = ["git", "-C", str(repo)]
    # the freeze logged the document hash in the internal decision log; remove it in the clone so that
    # the "not logged" refusal is exercised
    doc = R.sha256_bytes((io.ROOT / R.PREREG).read_bytes())
    dm = repo / "decision_log.md"
    dm.write_text(dm.read_text().replace(doc, "<sha256 removed in this test>"))
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "--allow-empty", "-m", "t"], check=True)
    subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "tag", "-a", A.TAG,
                        "-m", "t"], check=True)
    monkeypatch.setattr(io, "ROOT", Path(repo))
    monkeypatch.setattr(R.io, "ROOT", Path(repo))
    monkeypatch.setattr(A.io, "ROOT", Path(repo))
    # tagged, nothing changed, but the document hash is not logged -> refuses
    with pytest.raises(SystemExit, match="not logged"):
        R.check_frozen()
    cfgp = repo / R.CONFIG
    cfgp.write_text(cfgp.read_text() + "\n# edit\n")
    with pytest.raises(SystemExit, match="differs"):
        R.check_frozen()
