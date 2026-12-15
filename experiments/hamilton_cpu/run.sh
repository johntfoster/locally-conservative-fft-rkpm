#!/usr/bin/env bash
# Run the complete validation suite on Hamilton with one CPU thread, so every
# reported CPU timing comes from the same host as the GPU studies.
# Run from the repository root on Hamilton:
#   PYTHON=/path/to/python bash experiments/hamilton_cpu/run.sh validation/hardware/hamilton-cpu-YYYYMMDD
# The validation scripts write validation/*.json|csv as usual; this wrapper also
# archives a copy with the host record. It refuses an existing output directory.
set -euo pipefail
OUT=${1:?usage: run.sh OUTDIR}
PYTHON=${PYTHON:-python3}
[ -e "$OUT" ] && { echo "refusing existing $OUT" >&2; exit 2; }
mkdir -p "$OUT/validation"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLBACKEND=Agg
"$PYTHON" - "$OUT/environment.json" <<'PY'
import json, os, platform, subprocess, sys, time
import numpy, scipy
cpu = [l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')]
git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()
json.dump(dict(host=platform.node(), cpu_model=cpu[0] if cpu else 'unrecorded', logical_cpus=os.cpu_count(),
               platform=platform.platform(), python=platform.python_version(), numpy=numpy.__version__,
               scipy=scipy.__version__, git_revision=git('rev-parse', 'HEAD'),
               dirty_paths=git('status', '--porcelain').splitlines(),
               threads={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
               loadavg_start=os.getloadavg(), started=time.strftime('%Y-%m-%dT%H:%M:%S%z')),
          open(sys.argv[1], 'w'), indent=1, sort_keys=True)
PY
make validate PYTHON="$PYTHON" 2>&1 | tee "$OUT/run.log"
cp validation/*.json validation/*.csv "$OUT/validation/"
"$PYTHON" - "$OUT/environment.json" <<'PY'
import json, os, sys, time
d = json.load(open(sys.argv[1])); d.update(loadavg_end=os.getloadavg(), finished=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
json.dump(d, open(sys.argv[1], 'w'), indent=1, sort_keys=True)
PY
echo "hamilton-cpu: complete" | tee -a "$OUT/run.log"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
