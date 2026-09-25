"""Generate engineering figures directly from the recorded 2D flow artifact."""
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'.agent-runtime/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import numpy as np


def main():
    artifact=json.loads((ROOT/'validation/periodic_flow_cpu.json').read_text())
    assert artifact['results']['passed']
    rows=artifact['results']['comparisons']
    case=max((r for r in rows if r['solver']=='fft-cg'),key=lambda r:r['n'])
    fig,axes=plt.subplots(1,3,figsize=(12,3.8),layout='constrained')
    for ax,field,label,cmap in zip(axes,['permeability','pressure','saturation'],
          ['Permeability','Pressure (last solve)','Water saturation (final)'],['viridis','coolwarm','Blues']):
        values=np.asarray(case[field])
        kwargs={'vmin':0.,'vmax':1.} if field=='saturation' else {}
        # Array indices are (x,y); transpose explicitly for plotted (horizontal x, vertical y).
        h=1. / case['n']
        padded=np.pad(values.T, 1, mode='wrap')
        image=ax.imshow(padded,origin='lower',extent=(-1.5*h,1+.5*h,-1.5*h,1+.5*h),cmap=cmap,**kwargs)
        ax.set_xlim(0,1)
        ax.set_ylim(0,1)
        ax.scatter([.25],[.5],marker='+',color='darkorange',s=75,linewidths=1.8)
        ax.scatter([.75],[.5],marker='x',color='darkred',s=40,linewidths=1.8)
        ax.set(xlabel='x',ylabel='y',title=label)
        fig.colorbar(image,ax=ax,shrink=.82)
    (ROOT/'figures').mkdir(exist_ok=True)
    for suffix in ('pdf','png'):
        fig.savefig(ROOT/f'figures/periodic_displacement.{suffix}',dpi=200)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(9,3.8),layout='constrained')
    labels={'sparse-lu':'Serial sparse LU','fft-cg':'FFT implicit (CG)',
            'fft-relaxation':'FFT relaxation'}
    for solver,label in labels.items():
        selected=sorted([r for r in rows if r['solver']==solver],key=lambda r:r['n'])
        for ax,key,title in zip(axes,['runtime_samples','pressure_samples'],
                               ['IMPES time stepping','Pressure solves']):
            x=[r['n']**2 for r in selected]
            values=np.array([r[key] for r in selected])
            median=np.median(values,axis=1)
            ax.errorbar(x,median,yerr=np.stack([median-values.min(axis=1),values.max(axis=1)-median]),
                        marker='o',capsize=3,label=label)
            ax.set(xscale='log',yscale='log',xlabel='Number of control volumes',ylabel='Time (s)',title=title)
            ax.grid(True,which='both',alpha=.2)
    counts = sorted({r['n']**2 for r in rows})
    for ax in axes:
        ax.set_xticks(counts, [str(count) for count in counts])
        ax.xaxis.set_minor_locator(NullLocator())
    axes[0].legend(fontsize=8)
    for suffix in ('pdf','png'):
        fig.savefig(ROOT/f'figures/periodic_solver_timing.{suffix}',dpi=200)
    plt.close(fig)


if __name__=='__main__':
    main()
