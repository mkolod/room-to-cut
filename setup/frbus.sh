#!/usr/bin/env bash
# FRB/US (pyfrbus 1.1.1 + LONGBASE data package) in its own venv inside the repo.
# pyfrbus pins sympy==1.3, which clashes with the main venv, so it lives in .venv-frbus
# (gitignored) and is called as a subprocess (src/roomtocut/analysis/frbus_worker.py).
# Downloads go to models/frbus/dl (gitignored) and are checked against the sha256 in
# config/prereg.yaml. Nothing is installed outside the repo (wheels land in the shared uv cache,
# covered by `uv cache prune` in [internal file]). Run from the repo root.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models/frbus/dl
UA="roomtocut-research/0.1 (+https://github.com/mkolod/room-to-cut)"
fetch() {  # url sha256
  local f="models/frbus/dl/$(basename "$1")"
  [ -f "$f" ] || curl -sSL -A "$UA" -o "$f" "$1"
  echo "$2  $f" | sha256sum -c -
}
fetch https://www.federalreserve.gov/econres/files/pyfrbus.zip \
  4db159a78d6a22fa361c25ea09f14dfdf119bb7d60c3c693c1568c16e606c265
fetch https://www.federalreserve.gov/econres/files/data_only_package.zip \
  089e3b410bfc6774c0a8a755eb7fe1ea879f2bcbb47f4acf6fdb1f8c38f0120a
(cd models/frbus && unzip -q -o dl/pyfrbus.zip && unzip -q -o dl/data_only_package.zip)
PY=$(uv python find 3.12)
uv venv -q --clear --python "$PY" .venv-frbus
VIRTUAL_ENV=.venv-frbus uv pip install -q -r models/frbus/requirements.txt
VIRTUAL_ENV=.venv-frbus uv pip install -q --no-deps ./models/frbus/pyfrbus
.venv-frbus/bin/python -c "import pyfrbus, sympy; assert sympy.__version__ == '1.3'; print('pyfrbus ok')"
