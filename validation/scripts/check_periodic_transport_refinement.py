"""Spatial and temporal refinement of the 2D evolving-mobility IMPES problem.

The reference is a numerical refinement, not an analytical or experimental
solution. Spatial comparisons use coincident lattice locations; they measure
convergence of the represented nodal saturation field, not cell-average exactness.
"""
import hashlib
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
from rkpm.artifacts import write_artifact, write_csv
from rkpm.periodic_transport import displacement


def run():
    metadata = dict(reference_kind='numerical refinement; no physical validation',
        source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in [ROOT/'rkpm/periodic_transport.py', ROOT/'rkpm/periodic_flow.py', ROOT/'rkpm/fcrkpm.py',
                                 ROOT/'rkpm/spectral_pressure.py', Path(__file__)]},
        final_time=.02, spatial_dt_max=.0001, temporal_n=24)
    spatial, temporal = [], []
    try:
        # Common small time-step cap reduces contamination of spatial refinement
        # by grid-dependent CFL limits. All recorded actual steps remain visible.
        spatial_runs = [displacement(n=n, final_time=.02, dt_max=.0001)
                        for n in (12, 24, 48, 96)]
        reference = spatial_runs[-1]['saturation']
        for r in spatial_runs[:-1]:
            sampled = reference[::96//r['n'], ::96//r['n']]
            error = r['saturation'] - sampled
            spatial.append(dict(n=r['n'], reference_n=96,
                saturation_l1=float(np.mean(abs(error))), saturation_l2=float(np.sqrt(np.mean(error**2))),
                runtime_seconds=r['runtime_seconds'], steps=r['steps'],
                mass_error=r['max_water_mass_error'], balance=r['max_cell_balance']))
        temporal_runs = [displacement(n=24, final_time=.02, dt_max=dt)
                         for dt in (.0004, .0002, .0001, .00005)]
        reference = temporal_runs[-1]['saturation']
        for dt, r in zip((.0004, .0002, .0001), temporal_runs[:-1]):
            error = r['saturation'] - reference
            temporal.append(dict(dt_max=dt, reference_dt=.00005,
                saturation_l1=float(np.mean(abs(error))), saturation_l2=float(np.sqrt(np.mean(error**2))),
                runtime_seconds=r['runtime_seconds'], steps=r['steps'],
                mass_error=r['max_water_mass_error'], balance=r['max_cell_balance']))
        for rows in (spatial, temporal):
            errors = [r['saturation_l1'] for r in rows]
            assert all(a > b > 0 for a,b in zip(errors, errors[1:])), errors
            assert all(r['mass_error'] < 1.e-11 and r['balance'] < 1.e-9 for r in rows)
        results = dict(spatial=spatial, temporal=temporal, passed=True)
    except Exception as error:
        write_artifact(f'periodic_transport_refinement_failed_{time.time_ns()}', 'convergence',
            dict(spatial=spatial, temporal=temporal, passed=False, error=repr(error)),
            directory=str(ROOT/'validation/failed'), **metadata)
        raise
    path=write_artifact('periodic_transport_refinement','convergence',results,**metadata)
    write_csv('periodic_transport_refinement', ['type','resolution','l1_error','l2_error','runtime_seconds'],
        [['spatial',r['n'],r['saturation_l1'],r['saturation_l2'],r['runtime_seconds']] for r in spatial]
        + [['temporal',r['dt_max'],r['saturation_l1'],r['saturation_l2'],r['runtime_seconds']] for r in temporal])
    print(path, flush=True)
    print(results, flush=True)


if __name__ == '__main__':
    run()
