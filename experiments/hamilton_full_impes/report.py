"""Generate the full IMPES timing report from audited complete trajectories."""
from pathlib import Path
import csv
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.check_full_impes_evidence import check, ROOT, ARCHIVE


def plot_results(protocol, rows):
    """Show the computed displacement and measured full-run costs."""
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'.agent-runtime/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    with np.load(ROOT/ARCHIVE/'run-01/fields_cuda_fft-cg.npz') as fields:
        saturation = fields['saturation']
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
    # Nodes are indexed (x,y); periodic padding keeps their plotted coordinates.
    h = 1./protocol['n']
    image = axes[0].imshow(np.pad(saturation.T, 1, mode='wrap'), origin='lower',
        extent=(-1.5*h, 1+.5*h, -1.5*h, 1+.5*h), interpolation='nearest',
        cmap='Blues', vmin=0., vmax=1.)
    axes[0].set(xlim=(0, 1), ylim=(0, 1), xlabel='x', ylabel='y',
                title='Final water saturation: GPU FFT–CG')
    parameters = rows['cuda', 'fft-cg']['parameters']
    for center, marker, color in [('injection_center', '+', 'darkorange'),
                                   ('production_center', 'x', 'darkred')]:
        x, y = parameters[center]
        axes[0].scatter([x], [y], marker=marker, color=color, s=55)
    fig.colorbar(image, ax=axes[0], shrink=.8)
    order = [('cpu', 'fft-cg'), ('cuda', 'fft-cg'),
             ('cpu', 'fft-relaxation'), ('cuda', 'fft-relaxation')]
    pressure = np.array([rows[key]['pressure_seconds'] for key in order])/60.
    total = np.array([rows[key]['runtime_seconds'] for key in order])/60.
    positions = np.arange(len(order))
    axes[1].barh(positions, pressure, label='Pressure solves', color='#3569a6')
    axes[1].barh(positions, total-pressure, left=pressure,
                 label='Other time stepping', color='#d89b35')
    axes[1].set_yticks(positions, ['CPU CG', 'GPU CG', 'CPU relaxation', 'GPU relaxation'])
    axes[1].invert_yaxis()
    axes[1].set(xlabel='Elapsed time (min)', title='One full IMPES run per combination')
    axes[1].legend(fontsize=8)
    axes[1].grid(axis='x', alpha=.2)
    axes[1].set_axisbelow(True)
    for extension in ('pdf', 'png'):
        fig.savefig(ROOT/f'figures/full_impes.{extension}', dpi=200)
    plt.close(fig)


def main():
    protocol, rows, comparisons = check(verify_fields=True)
    output = ROOT/'experiments/hamilton_full_impes'
    fields = ['solver', 'device', 'nodes', 'runtime_seconds', 'pressure_seconds',
              'setup_seconds', 'steps', 'pressure_iterations',
              'max_pressure_residual', 'max_cell_balance', 'max_water_mass_error',
              'saturation_difference', 'pressure_difference']
    records = []
    for solver in ('fft-cg', 'fft-relaxation'):
        for device in ('cpu', 'cuda'):
            row = rows[device, solver]
            record = dict(row, nodes=protocol['nodes'], **{
                k: comparisons[device, solver][k]
                for k in ('saturation_difference', 'pressure_difference')})
            records.append({k: record[k] for k in fields})
    with (output/'comparison.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(records)
    lines = ['# Full million-node IMPES: recorded single-run results', '',
             'Implementation/performance evidence. Each trajectory reaches physical time '
             + repr(protocol['final_time']) + '. One measured run per combination; '
             'no timing-variability estimate. The legacy `cuda` label denotes AMD HIP.', '',
             '| Solver | Device | Full stepping (s) | Pressure (s) | Steps | Pressure iterations |',
             '|---|---|---:|---:|---:|---:|']
    for row in records:
        lines.append('| ' + ' | '.join(str(row[k]) for k in
                     ('solver', 'device', 'runtime_seconds', 'pressure_seconds',
                      'steps', 'pressure_iterations')) + ' |')
    lines += ['', 'CPU/GPU total-time ratios:']
    for solver in ('fft-cg', 'fft-relaxation'):
        ratio = rows['cpu', solver]['runtime_seconds']/rows['cuda', solver]['runtime_seconds']
        lines.append(f'- {solver}: {ratio!r}')
    lines += ['', 'Final fields are compared with CPU FFT–CG. Pressure is the pressure '
              'used in the last IMPES update; saturation is after that update.', '',
              'Maximum saturation difference: ' + repr(max(c['saturation_difference'] for c in comparisons.values())),
              '', 'Maximum pressure difference: ' + repr(max(c['pressure_difference'] for c in comparisons.values())),
              '', 'Timing excludes setup and final reconstruction/transfer; pressure, '
              'transport, diagnostics and progress-observation overhead are included. '
              'See README.md and the archived protocol for the complete procedure.']
    (output/'REPORT.md').write_text('\n'.join(lines)+'\n')
    plot_results(protocol, rows)


if __name__ == '__main__':
    main()
