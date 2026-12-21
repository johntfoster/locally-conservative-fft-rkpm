#!/usr/bin/env bash
# Project tests run inside the development container by the shared
# "Tested computational environment" workflow (see LAYOUT.md / environment.yml).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$(command -v python || command -v python3)"
echo "Running the test suite with $PY"
make test PYTHON="$PY"
