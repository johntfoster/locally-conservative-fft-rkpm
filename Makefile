PYTHON ?= python3
LATEXMK ?= latexmk
BUILD_JOBS ?= 1
# Deterministic, non-oversubscribed defaults; explicit environment/CLI settings win.
export OPENBLAS_NUM_THREADS ?= 1
export OMP_NUM_THREADS ?= 1
export MKL_NUM_THREADS ?= 1
export TEXMFVAR := $(CURDIR)/.agent-runtime/tex-cache/var
export TEXMFCACHE := $(CURDIR)/.agent-runtime/tex-cache/cache
export MPLCONFIGDIR := $(CURDIR)/.agent-runtime/matplotlib
export PYTHONHASHSEED := 0

VALIDATION := validation/scripts

.NOTPARALLEL: reproduce

.PHONY: setup test validate figures paper provenance reproduce clean site

setup:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest -q tests tools/tests

validate:
	$(PYTHON) $(VALIDATION)/check_patch_test.py
	$(PYTHON) $(VALIDATION)/check_manufactured_convergence.py
	$(PYTHON) $(VALIDATION)/check_cellwise_conservation.py
	$(PYTHON) $(VALIDATION)/check_stabilization_spectrum.py
	$(PYTHON) $(VALIDATION)/check_fft_equivalence.py
	$(PYTHON) $(VALIDATION)/check_buckley_leverett.py
	$(PYTHON) $(VALIDATION)/check_formulation_comparison.py
	$(PYTHON) $(VALIDATION)/check_perturbed_sensitivity.py
	$(PYTHON) $(VALIDATION)/check_nitsche_penalty.py
	$(PYTHON) $(VALIDATION)/check_fc_darcy.py
	$(PYTHON) $(VALIDATION)/check_periodic_flow.py
	$(PYTHON) $(VALIDATION)/check_periodic_transport_refinement.py
	$(PYTHON) $(VALIDATION)/check_pressure_scaling.py
	$(PYTHON) $(VALIDATION)/emit_paper_macros.py

figures: validate
	mkdir -p "$(MPLCONFIGDIR)" figures
	$(PYTHON) scripts/plot_validation.py
	$(PYTHON) scripts/plot_periodic_flow.py

paper:
	mkdir -p "$(TEXMFVAR)" "$(TEXMFCACHE)"
	$(LATEXMK) -pdf -synctex=1 -interaction=nonstopmode -halt-on-error \
		-outdir=paper/build paper/main.tex

provenance:
	$(PYTHON) scripts/update_validation_provenance.py

validate-repository:
	$(PYTHON) scripts/validate_repository.py

site:
	$(PYTHON) scripts/build_site.py

reproduce: validate figures paper provenance validate-repository
	@echo "reproduce: complete"

clean:
	$(LATEXMK) -C -outdir=paper/build paper/main.tex || true
	rm -rf paper/build .agent-runtime/matplotlib
