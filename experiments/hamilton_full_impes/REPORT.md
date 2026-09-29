# Full million-node IMPES: recorded single-run results

Implementation/performance evidence. Each trajectory reaches physical time 0.02. One measured run per combination; no timing-variability estimate. The legacy `cuda` label denotes AMD HIP.

| Solver | Device | Full stepping (s) | Pressure (s) | Steps | Pressure iterations |
|---|---|---:|---:|---:|---:|
| fft-cg | cpu | 6066.746399176999 | 6014.443797750055 | 1073 | 23314 |
| fft-cg | cuda | 1165.3547229660007 | 1148.9695377630178 | 1073 | 23314 |
| fft-relaxation | cpu | 28960.567943640996 | 28908.097721403003 | 1073 | 121986 |
| fft-relaxation | cuda | 5130.105844305999 | 5113.438522764012 | 1073 | 121985 |

CPU/GPU total-time ratios:
- fft-cg: 5.205922522660078
- fft-relaxation: 5.645218407293657

Final fields are compared with CPU FFT–CG. Pressure is the pressure used in the last IMPES update; saturation is after that update.

Maximum saturation difference: 1.7749432479341465e-10

Maximum pressure difference: 5.383390955238099e-11

Timing excludes setup and final reconstruction/transfer; pressure, transport, diagnostics and progress-observation overhead are included. See README.md and the archived protocol for the complete procedure.
