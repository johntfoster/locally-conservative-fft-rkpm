#!/usr/bin/env bash
# Drive experiments/hamilton_cpu/run.sh from the workstation.
#   bash experiments/hamilton_cpu/remote.sh push  HOST REMOTE_DIR          # copy the working tree
#   bash experiments/hamilton_cpu/remote.sh start HOST REMOTE_DIR PYTHON   # launch detached
#   bash experiments/hamilton_cpu/remote.sh pull  HOST REMOTE_DIR          # fetch results
set -euo pipefail
cmd=$1 host=$2 dir=$3
stamp=${STAMP:-hamilton-cpu-$(date +%Y%m%d)}
root=$(cd "$(dirname "$0")/../.." && pwd)
case $cmd in
  push) rsync -a --exclude paper/build --exclude __pycache__ --exclude .venv --exclude extensions --exclude .agent-runtime \
          --exclude validation/candidates --exclude site/manuscript "$root/" "$host:$dir/" ;;
  start) ssh "$host" bash -c "'cd $dir && PYTHON=$4 nohup bash experiments/hamilton_cpu/run.sh validation/hardware/$stamp > hamilton-cpu.nohup 2>&1 < /dev/null & echo started'" ;;
  pull) rsync -a "$host:$dir/validation/hardware/$stamp" "$root/validation/hardware/"
        rsync -a "$host:$dir/validation/hardware/$stamp/validation/" "$root/validation/" ;;
esac
