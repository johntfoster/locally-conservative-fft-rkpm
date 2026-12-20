#!/usr/bin/env bash
# Project-specific Codespace steps for locally-conservative-fft-rkpm (run by post-create.sh).
set -euo pipefail
python3 .agent/shared/tools/research_project.py check
printf '\nProject targets: make test, make validate, make figures, make paper, make site.\n'
