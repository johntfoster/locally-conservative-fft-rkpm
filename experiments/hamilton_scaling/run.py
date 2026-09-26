"""Same-host FP64 stabilized pressure scaling; run in isolated recorded checkout."""
from pathlib import Path
import argparse, hashlib, json, os, platform, resource, sys, time, traceback
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument('--checkout',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--grids',type=int,nargs='+',default=[64,128,256,512,1000])
parser.add_argument('--repeats',type=int,default=3)
a=parser.parse_args();sys.path.insert(0,str(a.checkout))
from rkpm.periodic_flow import PeriodicDarcy
from rkpm.spectral_pressure import SpectralPressure
import cupy as cp
assert cp.cuda.runtime.is_hip
out=a.output;out.mkdir(parents=True,exist_ok=False)
def write(name,data):
 (out/name).write_text(json.dumps(data,indent=2)+'\n')
def host_array(x,device):
 return cp.asnumpy(x) if device=='cuda' else np.asarray(x)
metadata=dict(verification_category='implementation',scope='Single heterogeneous pressure solve at initial saturation of the periodic displacement; not a complete IMPES trajectory.',grids=a.grids,repeats=a.repeats,pressure_rtol=1.e-10,field_tolerance=1.e-7,balance_tolerance=1.e-9,operator_relative_tolerance=1.e-11,nodes='n*n',pressure_coefficients='2*n*n',runtime='HIP/ROCm',python=sys.version,numpy=np.__version__,cupy=cp.__version__,platform=platform.platform(),device_name=cp.cuda.runtime.getDeviceProperties(0)['name'].decode(),threads={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),source_sha256={str(p.relative_to(a.checkout)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((a.checkout/'rkpm').glob('*.py'))},timing='Sequential same-host runs, one CPU thread; synchronized warmed solves from zero initial guess. Setup, final field transfer and validation excluded and recorded separately. Other host/display activity not disabled.')
write('protocol.json',metadata)
# Warm all solver kernel branches before the measured grid sequence.
for device in ('cpu','cuda'):
 h=PeriodicDarcy(24);s=SpectralPressure(h,device);xp=s.xp;x=xp.arange(24)/24;xx,yy=xp.meshgrid(x,x,indexing='ij');q=xp.sin(2*xp.pi*xx)*xp.cos(2*xp.pi*yy);k=xp.exp(xp.sin(2*xp.pi*xx)*xp.cos(2*xp.pi*yy))
 for method in ('cg','relaxation'):s.solve(q,k,method=method)
 s.synchronize()
del h,s,xp,x,xx,yy,q,k
rows=[]
for n in a.grids:
 try:
  setup=time.perf_counter();h=PeriodicDarcy(n);host_setup=time.perf_counter()-setup
  x,y=np.meshgrid(np.arange(n)/n,np.arange(n)/n,indexing='ij')
  k=np.exp(np.log(3.)*np.sin(2*np.pi*x)*np.cos(2*np.pi*y))*(.05**2+(1-.05)**2/5.)
  def well(cx):
   dx,dy=(x-cx+.5)%1-.5,(y-.5+.5)%1-.5
   w=np.exp(-(dx**2+dy**2)/(2*.07**2));return w/(h.volume*w.sum())
  source=well(.25)-well(.75)
  ztest=np.random.default_rng(723).normal(size=(2,n,n))
  # Independent unbatched CPU action; no global sparse matrix or factorization.
  reference=h.apply(ztest,k,'fft').reshape(ztest.shape)
  cpu_fields={};grid_rows=[]
  for device in ('cpu','cuda'):
   setup=time.perf_counter();s=SpectralPressure(h,device);xp=s.xp;kd=xp.asarray(k);qd=xp.asarray(source);zd=xp.asarray(ztest);s.apply(zd,kd);s.inverse_apply(zd,kd.mean());s.synchronize();device_setup=time.perf_counter()-setup
   actions=[]
   for _ in range(a.repeats):
    s.synchronize();start=time.perf_counter();actual=s.apply(zd,kd);s.synchronize();actions.append(time.perf_counter()-start)
   action_error=float(np.max(abs(host_array(actual,device)-reference))/np.max(abs(reference)))
   assert action_error<metadata['operator_relative_tolerance']
   for method in ('cg','relaxation'):
    samples=[];iterations=[];residuals=[]
    for repeat in range(a.repeats):
     print(json.dumps(dict(event='start',n=n,device=device,method=method,repeat=repeat)),flush=True)
     s.synchronize();start=time.perf_counter();result=s.solve(qd,kd,method=method,rtol=metadata['pressure_rtol']);s.synchronize();elapsed=time.perf_counter()-start
     samples.append(elapsed);iterations.append(result['iterations']);residuals.append(result['residual'])
     print(json.dumps(dict(event='sample',n=n,device=device,method=method,seconds=elapsed,iterations=result['iterations'],residual=result['residual'])),flush=True)
     write(f'partial_{n}_{device}_{method}.json',dict(samples=samples,iterations=iterations,residuals=residuals))
    sol=result['solution'];flux=s.fluxes(sol,kd)
    balance=float(xp.max(abs(sum(flux[q]-xp.roll(flux[q],1,axis=q) for q in range(2))-h.volume*qd)))
    pressure=host_array(s.ifft(s.s*s.fft(sol[0]))+sol[1],device)
    coefficients=host_array(sol,device)
    assert balance<metadata['balance_tolerance']
    difference=None
    if device=='cpu':cpu_fields[method]=(pressure.copy(),coefficients.copy())
    else:
     difference=float(np.max(abs(pressure-cpu_fields[method][0])))
     assert difference<metadata['field_tolerance']
    method_error=float(np.max(abs(pressure-cpu_fields['cg'][0])))
    assert method_error<metadata['field_tolerance']
    np.savez_compressed(out/f'fields_{n}_{device}_{method}.npz',pressure=pressure,coefficients=coefficients)
    row=dict(n=n,nodes=n*n,pressure_coefficients=2*n*n,device=device,method=method,runtime_samples=samples,runtime_median=float(np.median(samples)),iterations=iterations,residuals=residuals,balance_max=balance,cpu_gpu_pressure_difference=difference,pressure_difference_from_cpu_cg=method_error,operator_samples=actions,operator_relative_error=action_error,host_setup_seconds=host_setup,device_setup_and_warmup_seconds=device_setup,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,passed=True)
    rows.append(row);grid_rows.append(row);write(f'result_{n}_{device}_{method}.json',row)
   del s,kd,qd,zd,actual,result,sol,flux,coefficients,pressure
   if device=='cuda':cp.get_default_memory_pool().free_all_blocks()
  write(f'grid_{n}.json',dict(passed=True,rows=grid_rows))
  del h,reference,ztest,cpu_fields,x,y,k,source
 except Exception as e:
  write(f'failed_{n}_{time.time_ns()}.json',dict(passed=False,error=repr(e),traceback=traceback.format_exc(),rows=rows));raise
write('summary.json',dict(passed=True,rows=rows,verification_category='implementation'))
print('SCALING COMPLETE',flush=True)
