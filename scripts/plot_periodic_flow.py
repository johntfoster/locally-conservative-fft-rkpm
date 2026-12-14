"""Periodic displacement fields and IMPES solver timing as PGF (texfig)."""
from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agent/shared/tools/figures"))
import texfig  # noqa: E402


def main():
    texfig.setup()
    artifact = json.loads((ROOT / 'validation/periodic_flow_cpu.json').read_text())
    assert artifact['results']['passed']
    rows = artifact['results']['comparisons']
    case = max((r for r in rows if r['solver'] == 'fft-cg'), key=lambda r: r['n'])
    fig, axes = texfig.figure(width=1.0, aspect=0.33, ncols=3)
    for ax, field, label, cmap in zip(axes, ['permeability', 'pressure', 'saturation'],
                                      ['permeability', 'pressure (last solve)', 'water saturation'],
                                      ['viridis', 'coolwarm', 'Blues']):
        values = np.asarray(case[field])
        kwargs = {'vmin': 0., 'vmax': 1.} if field == 'saturation' else {}
        h = 1. / case['n']
        padded = np.pad(values.T, 1, mode='wrap')   # array indices are (x, y)
        image = ax.imshow(padded, origin='lower', extent=(-1.5 * h, 1 + .5 * h, -1.5 * h, 1 + .5 * h),
                          cmap=cmap, rasterized=True, **kwargs)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.scatter([.25], [.5], marker='+', color='darkorange', s=40, linewidths=1.2)
        ax.scatter([.75], [.5], marker='x', color='darkred', s=24, linewidths=1.2)
        ax.set(xlabel='$x$', ylabel='$y$', title=label)
        ax.set_aspect('equal')
        fig.colorbar(image, ax=ax, shrink=.8)
    texfig.save(fig, ROOT / 'figures/periodic_displacement')
    fig, axes = texfig.figure(width=1.0, aspect=0.36, ncols=2)
    labels = {'sparse-lu': 'sparse LU', 'fft-cg': 'FC--CG', 'fft-relaxation': 'FC relaxation'}
    for i, (solver, label) in enumerate(labels.items()):
        selected = sorted([r for r in rows if r['solver'] == solver], key=lambda r: r['n'])
        for ax, key, title in zip(axes, ['runtime_samples', 'pressure_samples'],
                                  ['IMPES time stepping', 'pressure solves within IMPES']):
            x = [r['n']**2 for r in selected]
            values = np.array([r[key] for r in selected])
            median = np.median(values, axis=1)
            ax.errorbar(x, median, yerr=np.stack([median - values.min(axis=1), values.max(axis=1) - median]),
                        marker='o', ms=3, capsize=2, color=f'C{i}', label=label)
            ax.set(xscale='log', yscale='log', xlabel='control volumes', ylabel='time (s)', title=title)
            ax.grid(True, which='both', alpha=.2)
    counts = sorted({r['n']**2 for r in rows})
    for ax in axes:
        ax.set_xticks(counts, [str(c) for c in counts])
        ax.minorticks_off()
    axes[0].legend(loc='upper left')
    texfig.save(fig, ROOT / 'figures/periodic_solver_timing')


if __name__ == '__main__':
    main()
