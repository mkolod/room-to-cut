"""Freeze guard (src/roomtocut/analysis/run.py, analysis.load)."""
import subprocess
from pathlib import Path

import pytest

from roomtocut.analysis import analysis as A
from roomtocut.analysis import run as R
from roomtocut.utils import io

# exploratory modules written after the frozen run; deliberately not frozen (the internal decision log,
# 2026-10-26, the paper diagnosis)
NOT_FROZEN = {"src/roomtocut/analysis/diag.py"}


def _clone_without_tags(tmp_path, monkeypatch) -> Path:
    """A throwaway clone with the tags deleted, so the pre-freeze refusals can be exercised
    after the real freeze."""
    repo = tmp_path / "r"
    subprocess.run(["git", "clone", "-q", str(io.ROOT), str(repo)], check=True)
    tags = subprocess.run(["git", "-C", str(repo), "tag", "--list", "prereg-*"],
                          capture_output=True, text=True, check=True).stdout.split()
    for t in tags:
        subprocess.run(["git", "-C", str(repo), "tag", "-d", t], check=True, capture_output=True)
    for m in (io, R.io, A.io):
        monkeypatch.setattr(m, "ROOT", Path(repo))
    return repo


def _no_tags_fetched() -> bool:
    """True in a clone made without tags (e.g. a default shallow CI checkout), where the frozen
    state cannot be seen; a clone that has tags but lacks prereg-v2 still fails the test."""
    out = subprocess.run(["git", "tag", "--list"], cwd=io.ROOT, capture_output=True, text=True,
                         check=False)
    return out.returncode != 0 or not out.stdout.strip()


@pytest.mark.skipif(_no_tags_fetched(), reason="clone has no git tags (checkout without tags)")
def test_tag_exists():
    """The paper was frozen under prereg-v2 on 2026-10-26."""
    assert A.frozen()


def test_real_inputs_refused_before_freeze(tmp_path, monkeypatch):
    _clone_without_tags(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        A.load(A.cfg(), real=False)
    with pytest.raises(PermissionError):
        A.load(A.cfg(), real=True)


def test_runner_refuses_before_freeze(tmp_path, monkeypatch):
    _clone_without_tags(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="not frozen"):
        R.check_frozen()


def test_frozen_paths_cover_every_module_and_exist():
    mods = {str(p.relative_to(io.ROOT)) for p in (io.ROOT / "src" / "roomtocut").rglob("[!_]*.py")}
    assert mods - NOT_FROZEN <= set(R.FROZEN_PATHS)
    for p in R.FROZEN_PATHS:
        assert (io.ROOT / p).exists(), p


def test_runner_refuses_on_diff_and_config_hash(tmp_path, monkeypatch):
    """In a throwaway clone: tag, then change the config -> the runner refuses."""
    repo = _clone_without_tags(tmp_path, monkeypatch)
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
    # tagged, nothing changed, but the document hash is not logged -> refuses
    with pytest.raises(SystemExit, match="not logged"):
        R.check_frozen()
    cfgp = repo / R.CONFIG
    cfgp.write_text(cfgp.read_text() + "\n# edit\n")
    with pytest.raises(SystemExit, match="differs"):
        R.check_frozen()
