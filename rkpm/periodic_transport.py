"""Two-dimensional incompressible, gravity-free IMPES water displacement.

Periodic boundaries isolate FFT structure. Equal smooth injection/production
regions drive flow through a heterogeneous medium. Water and oil use quadratic
relative permeabilities. No saturation clipping or local mass correction is used.
Pressure relaxation is an alternative elliptic solver within the same IMPES
update, not a change of the physical model.
"""
from __future__ import annotations

import time
import numpy as np

from .periodic_flow import PeriodicDarcy
from .spectral_pressure import SpectralPressure


def displacement(n=24, final_time=.02, solver='fft-cg', device='cpu',
                 dt_max=.001, pressure_rtol=1.e-10, viscosity_ratio=5.,
                 porosity=.2, cfl=.5):
    if solver not in ('fft-cg', 'fft-relaxation', 'sparse-lu'):
        raise ValueError('unknown pressure solver')
    if device != 'cpu' and solver == 'sparse-lu':
        raise ValueError('sparse-lu reference is CPU only')
    if final_time <= 0 or dt_max <= 0 or not 0 < cfl < 1 or viscosity_ratio <= 0 or porosity <= 0:
        raise ValueError('invalid time, CFL, viscosity or porosity')
    setup_start = time.perf_counter()
    # Direct image-particle matrices are assembled only for the sparse reference.
    host = PeriodicDarcy(n, direct=(solver == 'sparse-lu'))
    parameters = dict(porosity=porosity, viscosity_ratio=viscosity_ratio,
        initial_saturation=.05, permeability_amplitude=3., well_width=.07,
        injection_center=[.25, .5], production_center=[.75, .5],
        support_radius_in_spacings=host.support, penalty=host.penalty,
        cfl=cfl, dt_max=dt_max, pressure_rtol=pressure_rtol)
    spectral = SpectralPressure(host, device)
    xp = spectral.xp
    x, y = xp.meshgrid(xp.arange(n) / n, xp.arange(n) / n, indexing='ij')
    permeability = xp.exp(np.log(parameters["permeability_amplitude"]) * xp.sin(2 * xp.pi * x) * xp.cos(2 * xp.pi * y))
    def well(cx, cy):
        dx, dy = (x - cx + .5) % 1. - .5, (y - cy + .5) % 1. - .5
        w = xp.exp(-(dx**2 + dy**2) / (2 * parameters["well_width"]**2))
        return w / (host.volume * w.sum())
    source = well(*parameters['injection_center']) - well(*parameters['production_center'])
    injection, production = xp.maximum(source, 0), xp.minimum(source, 0)
    saturation = xp.full((n, n), parameters['initial_saturation'])
    initial_water = float(porosity * host.volume * saturation.sum())
    pore_volume = porosity * host.volume
    slope_bound = (viscosity_ratio + 1)**2 / (2 * viscosity_ratio)
    def fractions(s):
        water, oil = s**2, (1 - s)**2 / viscosity_ratio
        return water + oil, water / (water + oil)
    spectral.synchronize()
    setup_seconds = time.perf_counter() - setup_start
    history, t, integrated_source = [], 0., 0.
    pressure_seconds = 0.
    max_balance, max_residual = 0., 0.
    total_iterations = 0
    initial = None
    start = time.perf_counter()
    while t < final_time - 1.e-15:
        mobility, fractional_flow = fractions(saturation)
        k = permeability * mobility
        spectral.synchronize()
        pressure_start = time.perf_counter()
        if solver == 'sparse-lu':
            result = host.solve_sparse(source, k)
            z = result['solution'].reshape(2, n, n)
        else:
            result = spectral.solve(source, k,
                method='cg' if solver == 'fft-cg' else 'relaxation',
                rtol=pressure_rtol, initial=initial)
            z = result['solution']
        initial = z
        spectral.synchronize()
        pressure_seconds += time.perf_counter() - pressure_start
        total_iterations += result['iterations']
        max_residual = max(max_residual, result['residual'])
        flux = spectral.fluxes(z, k) if solver != 'sparse-lu' else host.fluxes(z, k, 'direct')
        balance = sum(flux[q] - xp.roll(flux[q], 1, axis=q) for q in range(2)) - host.volume * source
        max_balance = max(max_balance, float(xp.max(abs(balance))))
        outflow = -host.volume * production
        for q in range(2):
            outflow = outflow + xp.maximum(flux[q], 0) + xp.maximum(-xp.roll(flux[q], 1, axis=q), 0)
        dt = min(dt_max, final_time - t, float(cfl * pore_volume / (slope_bound * outflow.max())))
        water_divergence = xp.zeros_like(saturation)
        for q in range(2):
            upstream = xp.where(flux[q] >= 0, fractional_flow, xp.roll(fractional_flow, -1, axis=q))
            water_flux = flux[q] * upstream
            water_divergence += water_flux - xp.roll(water_flux, 1, axis=q)
        water_source = injection + production * fractional_flow
        saturation = saturation + dt / pore_volume * (host.volume * water_source - water_divergence)
        integrated_source += dt * host.volume * float(water_source.sum())
        t += dt
        mass_error = float(pore_volume * saturation.sum()) - initial_water - integrated_source
        smin, smax = float(saturation.min()), float(saturation.max())
        if smin < -1.e-10 or smax > 1 + 1.e-10:
            raise RuntimeError(f'saturation outside physical range: {smin}, {smax}')
        history.append(dict(time=t, dt=dt, water_mass_error=mass_error,
            saturation_min=smin, saturation_max=smax, pressure_iterations=result['iterations']))
    spectral.synchronize()
    runtime = time.perf_counter() - start
    def host_array(a):
        return xp.asnumpy(a) if device == 'cuda' else np.asarray(a)
    return dict(n=n, solver=solver, device=device, final_time=final_time, parameters=parameters,
        pore_volumes_injected=final_time * host.volume * float(injection.sum()) / porosity,
        setup_seconds=setup_seconds, runtime_seconds=runtime, pressure_seconds=pressure_seconds,
        pressure_iterations=total_iterations, max_pressure_residual=max_residual,
        max_cell_balance=max_balance, max_water_mass_error=max(abs(v['water_mass_error']) for v in history),
        steps=len(history), history=history, saturation=host_array(saturation),
        permeability=host_array(permeability), source=host_array(source),
        pressure=host_array(spectral.pressure(z)))
