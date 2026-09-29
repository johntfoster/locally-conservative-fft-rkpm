export RKPM_GPU_ROOT=/home/john/.local/share/fft-rkpm-gpu/20260926
export RKPM_SDK_SITE="$RKPM_GPU_ROOT/venv/lib/python3.12/site-packages"
export ROCM_HOME="$RKPM_SDK_SITE/_rocm_sdk_devel"
export LD_LIBRARY_PATH="$ROCM_HOME/lib:$RKPM_SDK_SITE/_rocm_sdk_core/lib:$RKPM_SDK_SITE/_rocm_sdk_libraries/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PATH="$RKPM_GPU_ROOT/venv/bin:$PATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONNOUSERSITE=1
