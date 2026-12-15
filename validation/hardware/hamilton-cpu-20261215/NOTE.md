# Hamilton CPU validation run, 2026-12-15

`experiments/hamilton_cpu/run.sh` ran the complete `make validate` on Hamilton
(AMD Ryzen AI MAX+ 395, one thread; see `environment.json`) from the working
tree whose `rkpm/`, `validation/scripts/` and `Makefile` hashes matched the
workstation copy byte for byte. The `validation/` artifacts in the repository
root are the ones pulled from this run, so every CPU timing in the manuscript
comes from this host.

`SHA256SUMS` was written before the wrapper appended its final line
`hamilton-cpu: complete` to `run.log`, so `sha256sum -c SHA256SUMS` reports
`run.log` as changed. Removing that last line restores the recorded digest
(`head -n -1 run.log | sha256sum`). Every other file verifies. The wrapper now
writes the checksums last.
