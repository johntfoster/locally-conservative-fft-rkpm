"""Gate the VC-NSNI method with a Nitsche boundary and record the SCNI baseline.

Thresholds are explicit and fixed: patch/equations 1e-11, cellwise
flux-relative balance 1e-10, and monotone manufactured error with fitted L2
rate >=1.5 over 8,16,32. The convergence gate detects clear loss of order; it
is not a claim of an exact asymptotic rate or a proof of stability.

Boundary data are imposed weakly (symmetric Nitsche on the total pressure, one
computed penalty per boundary segment), so the boundary trace error is a
discretization error: it is recorded for every case (``trace_error`` is its
maximum over the boundary quadrature points, ``weak_trace_error_l2`` its
relative L2 norm) and gated at the patch tolerance only on the patch tests,
where the solution is reproduced. The superseded point-constraint method
imposed the trace strongly; its record is under ``validation/superseded/``.

The same gates are applied to both paths. Only the manuscript's method
(``vc_nsni_nitsche``) gates ``passes``; the boundary-smoothed SCNI/Nitsche
comparison baseline keeps its own ``baseline_passes`` flag and its failures are
retained in the artifact and reported, never removed or re-thresholded. The
perturbed baseline 8/16/32 rate gate fails (fitted 1.388 < 1.5); see
``perturbed_sensitivity`` for the multi-seed and n=64 extension.
"""
from __future__ import annotations
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from validation.scripts.setup_metadata import darcy_setup
from rkpm import artifacts
from rkpm.cloud import uniform_1d, perturbed_1d, uniform_2d, perturbed_2d
from rkpm.domains import build_domains
from rkpm import eg, cwf
from rkpm.nsni import operators

PATHS = ('scni_nitsche', 'vc_nsni_nitsche')
SIZES = (8, 16, 32)
PATCH_TOL, BALANCE_TOL = 1.e-11, 1.e-10
MIN_RATE = 1.5
SVD_RELATIVE_THRESHOLD = 1.e-10
SEED = 7


def cloud(n, dim, perturbed):
    if dim == 1:
        return perturbed_1d(n, seed=SEED) if perturbed else uniform_1d(n)
    return perturbed_2d(n, n, seed=SEED) if perturbed else uniform_2d(n, n)


def execute(path, X, dom, radius, source, exact, kappa=1., eta=4.):
    if path not in PATHS:
        # 'vc_nsni_cwf2' named the superseded point-constraint method.
        raise ValueError(f'unknown path {path!r}; expected one of {PATHS}')
    if path == PATHS[1]:
        state = cwf.assemble(X, dom, radius, source=source, bc=exact, kappa=kappa, eta=eta)
        c, o, p = cwf.solve(state)
        diag = cwf.diagnostics(state, c, o)
        # Balance of the solution rounded to double precision, the form a
        # transport step would consume; the refined balance above is measured
        # on the extended-precision solution that the refinement drives.
        _, diag['double_precision_balance'] = cwf.balance(
            state, np.asarray(c, dtype=float), np.asarray(o, dtype=float))
        diag['trace_error'] = diag['weak_trace_error_max']
        constants = state['penalty_constants']
        diag.update(theta=state['theta'], penalty_constant_min=float(constants.min()),
                    penalty_constant_median=float(np.median(constants)),
                    penalty_constant_max=float(constants.max()))
    else:
        state = eg.assemble_darcy(X, kappa, radius, dom, source=source, bc=exact, eta=eta)
        c, o, p = eg.solve_darcy(state)
        R = eg.local_balance_residual(state, c, o)
        F = eg.interface_fluxes(state, c, o)
        B = eg.boundary_fluxes(state, c, o)
        scale = np.abs(state['V'] * state['source_nodes'])
        np.add.at(scale, state['i'], np.abs(F))
        np.add.at(scale, state['j'], np.abs(F))
        np.add.at(scale, state['boundary']['owner'], np.abs(B))
        residual = state['A'] @ np.concatenate([c, o]) - state['b']
        diag = dict(trace_error=None, max_abs_residual=float(np.max(np.abs(R))),
                    max_relative_balance_error=float(np.max(np.abs(R)/np.maximum(scale,1.e-300))),
                    projected_equation_residual=float(np.max(np.abs(residual))/max(np.max(np.abs(state['b'])),1.)),
                    gauge_error=float(abs(dom['volume'] @ c)), gauge_multiplier=None)
    return state, c, o, p, diag


def record(path, test, dim, perturbed, n, diag, **extra):
    item = dict(path=path, test=test, dim=dim, cloud='perturbed' if perturbed else 'uniform',
                n=n**dim, h=1/n, patch_error=None, l2_relative_error=None, **diag, **extra)
    item['passes'] = bool(item['max_relative_balance_error'] < BALANCE_TOL
                          and item['projected_equation_residual'] < PATCH_TOL
                          and (test != 'patch' or item['trace_error'] is None or item['trace_error'] < PATCH_TOL)
                          and (item['patch_error'] is None or item['patch_error'] < PATCH_TOL))
    return item


def patch_cases():
    cases = []
    for path in PATHS:
        for dim in (1,2):
            for pert in (False,True):
                for n in ((16,32,64) if dim==1 else (8,16)):
                    X, _, a = cloud(n, dim, pert)
                    dom = build_domains(X)
                    exact = lambda x: 1 + x @ np.arange(2,2+dim)
                    _, _, _, p, diag = execute(path, X, dom, a, None, exact)
                    item = record(path,'patch',dim,pert,n,diag)
                    item['patch_error'] = float(np.max(np.abs(p-exact(X))))
                    item['passes'] &= item['patch_error'] < PATCH_TOL
                    cases.append(item)
    return cases


def manufactured_cases():
    cases, convergence = [], []
    exact = lambda x: 1+x[:,0]+np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
    source = lambda x: 2*np.pi**2*np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
    for path in PATHS:
        for pert in (False,True):
            sequence, trace = [], []
            for n in SIZES:
                X, _, a = cloud(n,2,pert)
                dom = build_domains(X)
                _, _, _, p, diag = execute(path,X,dom,a,source,exact)
                e = float(np.sqrt(np.sum(dom['volume']*(p-exact(X))**2)/np.sum(dom['volume']*exact(X)**2)))
                item = record(path,'manufactured',2,pert,n,diag)
                item['l2_relative_error'] = e
                item['passes'] &= np.isfinite(e)
                cases.append(item); sequence.append(e); trace.append(diag.get('weak_trace_error_l2'))
            rate = float(np.polyfit(np.log(1/np.asarray(SIZES)), np.log(sequence),1)[0])
            convergence.append(dict(path=path, cloud='perturbed' if pert else 'uniform',
                                    sizes=list(SIZES), errors=sequence, rate=rate, finest_error=sequence[-1],
                                    minimum_rate=MIN_RATE,
                                    # Measurement, not gated: relative L2 boundary trace error of the weak data.
                                    weak_trace_errors=trace if path == PATHS[1] else None,
                                    weak_trace_rate=(float(np.polyfit(np.log(1/np.asarray(SIZES)), np.log(trace), 1)[0])
                                                     if path == PATHS[1] else None),
                                    passes=bool(rate >= MIN_RATE and np.all(np.diff(sequence)<0))))
    return cases, convergence


def conservation_cases():
    cases=[]
    for path in PATHS:
        for pert in (False,True):
            X, _, a = cloud(8,2,pert); dom=build_domains(X)
            scalar = np.where(X[:,0] < .5, 1.e3, 1.)
            for eta in (.01,.1,1.,10.):
                _, _, _, _, diag = execute(path,X,dom,a,lambda x:np.ones(len(x)),lambda x:1-x[:,0],scalar,eta)
                cases.append(record(path,'conservation',2,pert,8,diag,eta=eta,mobility='scalar',contrast=1.e3))
            if path == PATHS[1]:
                # Rotated SPD material: eigenvalue ratio 100, scalar region contrast 1000.
                angle=.37
                Q=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
                K=scalar[:,None,None]*(Q@np.diag([100.,1.])@Q.T)[None,:,:]
                for eta in (.01,.1,1.,10.):
                    _, _, _, _, diag = execute(path,X,dom,a,lambda x:np.ones(len(x)),lambda x:1-x[:,0],K,eta)
                    cases.append(record(path,'anisotropic_conservation',2,pert,8,diag,eta=eta,mobility='rotated_spd',contrast=1.e3,anisotropy=100.))
    return cases


def algebra_and_stability():
    algebra, stability = [],[]
    for pert in (False,True):
        X, _, a=cloud(6,2,pert); dom=build_domains(X)
        op=operators(X,dom,a)
        affine=np.column_stack([np.ones(len(X)),X])
        def check(name,error,tol):
            algebra.append(dict(test=name,cloud='perturbed' if pert else 'uniform',error=float(error),tolerance=tol,passes=bool(error<tol)))
        check('vc_integration',max(np.max(np.abs(op['Gtest'][q].T@dom['volume']-op['integration_target'][:,q])) for q in range(2)),1.e-12)
        reproduction=[]
        for q in range(2):
            target=np.zeros_like(affine); target[:,q+1]=1.
            reproduction.append(np.max(np.abs(op['implicit'][q]@affine-target)))
        check('implicit_gradient_reproduction',max(reproduction),1.e-12)
        check('implicit_affine_derivative',max(np.max(np.abs(H@affine)) for Hs in op['H'] for H in Hs),1.e-10)
        check('nsni_affine_energy',np.max(np.abs(op['K_stabilization']@affine)),1.e-11)
        st=cwf.assemble(X,dom,a,bc=lambda x:1+x[:,0])
        sv=np.linalg.svd(st['augmented'].toarray(),compute_uv=False)
        nullity=int(np.count_nonzero(sv < SVD_RELATIVE_THRESHOLD*sv[0]))
        s0=np.linalg.svd(op['K_unstabilized'].toarray(),compute_uv=False)
        s1=np.linalg.svd(op['K'].toarray(),compute_uv=False)
        stability.append(dict(cloud='perturbed' if pert else 'uniform',n=len(X),
                              min_singular_value=float(sv[-1]),max_singular_value=float(sv[0]),
                              condition_number=float(sv[0]/sv[-1]),nullity=nullity,
                              smooth_nullity_unstabilized=int(np.count_nonzero(s0 < SVD_RELATIVE_THRESHOLD*s0[0])),
                              smooth_nullity_stabilized=int(np.count_nonzero(s1 < SVD_RELATIVE_THRESHOLD*s1[0])),
                              relative_asymmetry=float(np.linalg.norm((op['K']-op['K'].T).toarray())/np.linalg.norm(op['K'].toarray())),
                              passes=bool(nullity==0 and np.all(np.isfinite(sv)))))
    return algebra,stability


def main():
    cases=patch_cases()
    print('patch cases complete',flush=True)
    more,conv=manufactured_cases(); cases+=more
    print('manufactured cases complete',flush=True)
    cases+=conservation_cases()
    algebra,stability=algebra_and_stability()
    results=dict(setup=darcy_setup(svd_relative_threshold=SVD_RELATIVE_THRESHOLD, delta=0.3, patch_sizes_1d=[16,32,64], patch_sizes_2d=[8,16], conservation_size=8, algebra_size=6, tensor_angle_radians=0.37, interface_x=0.5, eta_sweep=[0.01,0.1,1.0,10.0], manufactured_exact="1+x+sin(pi*x)*sin(pi*y)", manufactured_source="2*pi**2*sin(pi*x)*sin(pi*y)", conservation_source=1.0, conservation_boundary="1-x on all sides", residual_diagnostic="projected_equation_residual is the normalized residual of the full system bordered by the mean-pressure row on the named path"),paths=list(PATHS),cases=cases,convergence=conv,algebra=algebra,stability=stability,
                 patch_tolerance=PATCH_TOL,balance_tolerance=BALANCE_TOL,seed=SEED,
                 ratio_metric='abs(cell residual)/(sum abs(interior flux)+sum abs(boundary flux)+abs(cell source))',
                 named_path_anisotropy_supported=True,baseline_anisotropy_supported=False,
                 boundary_extension='Symmetric Nitsche on the total pressure with one computed penalty per boundary segment; the Nitsche flux closes every boundary-cell balance; mean-pressure multiplier',
                 theta=cwf.DEFAULT_THETA, penalty_range_tolerance=cwf.RANGE_TOLERANCE,
                 trace_gate_scope='weak trace error gated at the patch tolerance on patch tests only; recorded on all cases',
                 passes=bool(all(c['passes'] for c in cases+conv if c['path']==PATHS[1])
                             and all(c['passes'] for c in algebra+stability)),
                 baseline_passes=bool(all(c['passes'] for c in cases+conv if c['path']==PATHS[0])),
                 baseline_failures=[c for c in cases+conv if c['path']==PATHS[0] and not c['passes']],
                 gate_scope='passes gates vc_nsni_nitsche (the manuscript method) and the shared algebra/solvability checks; the SCNI/Nitsche baseline result is recorded in baseline_passes with unchanged thresholds')
    # Historical failed comparisons are retained before an updated run is written.
    try:
        old=artifacts.load('formulation_comparison')
        if not old['results'].get('passes',False):
            import hashlib,json
            digest=hashlib.sha256(json.dumps(old,sort_keys=True).encode()).hexdigest()[:12]
            directory=os.path.join(artifacts.VALIDATION_DIR,'failed')
            os.makedirs(directory,exist_ok=True)
            with open(os.path.join(directory,'formulation_comparison_'+digest+'.json'),'w') as fh:
                json.dump(old,fh,sort_keys=True,indent=2); fh.write('\n')
    except FileNotFoundError:
        pass
    out=artifacts.write_artifact('formulation_comparison','implementation',results)
    columns=['path','test','dim','cloud','n','h','patch_error','l2_relative_error',
             'max_relative_balance_error','trace_error','weak_trace_error_l2','passes']
    artifacts.write_csv('formulation_comparison',columns,[[c.get(k) for k in columns] for c in cases])
    print(out)
    for c in conv: print('convergence',c)
    for c in cases+conv+algebra+stability:
        if not c['passes']: print('FAILED',c)
    print('passes',results['passes'],'baseline_passes',results['baseline_passes'])
    if not results['passes']: raise SystemExit(1)


if __name__=='__main__':
    main()
