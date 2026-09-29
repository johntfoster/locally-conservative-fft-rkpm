# Offline reproduction supplement

The versioned supplement contains the committed project and pinned workflow as
Git bundles, the exact manuscript PDF and its build records, and SHA-256
manifests for both the package and restored files. Bundles preserve the original
numerical source commit IDs required by the provenance checks; a source ZIP
without Git objects would not. Reachable historical revisions are included but
are not evidence for the current manuscript.

No local Git configuration, credentials, untracked runtime, environment binaries,
or downloaded reference papers are packaged. Sources, numerical parameters,
requirements, recorded data, resolved/observed environment descriptions, and
licenses are tracked in the repository. The code license is Apache-2.0; manuscript
and data terms are specified by `LICENSES.md` and `licenses/`.

## Create a release

Commit the final candidate and initialize its pinned `.agent/shared` submodule.
Build and validate it before packaging. The packager checks clean tracked files
and pin identity; it is not a replacement for scientific validation or acceptance.

```sh
python scripts/package_supplement.py --output /absolute/delivery/rkpm-supplement.tar
```

A sibling `.sha256` file identifies the complete archive. Put the archive outside
tracked publication paths, preferably `.agent-runtime/delivery/`. Do not include
review snapshots inside it or the archive inside itself. A review snapshot may
contain the completed supplement and its checksum alongside the unpacked source;
its manifest then freezes both without a circular dependency. Package again
whenever the candidate changes, and never carry acceptance across changed bytes.

## Restore without a repository server

Verify the delivered archive against its separately recorded SHA-256, extract it,
and run:

```sh
python3 restore.py /absolute/path/to/new-checkout
```

The destination must not exist. Restoration verifies package bytes, restores both
Git repositories entirely from the included bundles, checks out the exact release
and workflow revisions, copies the built paper, and verifies every payload file.
Local-only Git protocol permission is scoped to that one submodule command. The
restored checkout retains the artifact source revisions for `git show`-based
provenance verification. Keep the extracted bundles if you want their local
remote URLs to remain usable.

Git does not preserve file modification times. Restoration assigns the same
recorded release timestamp to each verified payload file to avoid false freshness
failures. **Hashes establish delivered identity, not these timestamps.** A fresh
reproduction establishes execution on the receiving machine; no prior runtime or
new execution is implied by restoration.

## Environment and reproduction order

Install Git, Conda, and a working `latexmk`/pdfLaTeX toolchain. Dependency packages
and system LaTeX are not included in the archive. In the restored checkout:

```sh
conda env create -f environment.yml
conda activate locally-conservative-fft-rkpm
export PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make test
make reproduce
make site
```

`provenance/conda-environment.yml` records the tested resolved environment;
`provenance/execution-environment.json` records the execution platform, including
extended-precision properties. Consult `README.md` for platform-sensitive mixed
precision and finite-size timing limitations. `make reproduce` runs numerical
checks, macro/table generation, plotting, paper build, provenance, and repository
checks in order. `make site` writes a local linked artifact index, not a remote
publication. The restored original PDF is at `paper/build/main.pdf`.

Numerical parameters and algorithms are in `docs/FORMULATION.md`,
`docs/FORMULATION_COMPARISON.md`, and `validation/scripts/check_*.py`. Recorded
measurements are in `validation/`; failed historical prototype evidence is
explicitly separated under `validation/failed/`. Generated figures and manuscript
numbers must be regenerated, never edited by hand.

The supplement also includes the raw arrays and timing records for the optional
Hamilton pressure-scaling experiment. Default CPU reproduction audits these
archived hardware observations; it does not re-execute a GPU experiment. See
`docs/HAMILTON_GPU.md` and `experiments/hamilton_scaling/README.md` for the
separate hardware protocol and local field verification.

The complete million-node IMPES archive is also included under
`validation/hardware/hamilton-full-impes-20260928/`, with all four final field
arrays, full step histories, environment records, failed/interrupted evidence,
and checksums. `experiments/hamilton_full_impes/README.md` describes the single-run
protocol; its report and figure are regenerated from these records. The default
CPU workflow verifies this evidence without rerunning the optional Hamilton
experiment. Full-run timings and initial-state pressure-solve medians are
separate measurements and must not be pooled.
