"""Sequential million-node full IMPES runs using the unchanged scientific solver."""
from pathlib import Path
import argparse,hashlib,json,os,platform,subprocess,sys,time,traceback
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('--checkout',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();sys.path.insert(0,str(a.checkout))
from rkpm.periodic_transport import displacement
from rkpm.spectral_pressure import SpectralPressure
import cupy as cp
assert cp.cuda.runtime.is_hip
out=a.output;out.mkdir(parents=True,exist_ok=False)
def write(name,value):
 path=out/name;temp=path.with_suffix(path.suffix+'.tmp')
 temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(path)
metadata=dict(verification_category='implementation',scope='Complete evolving-mobility IMPES displacement to final time 0.02, 1000x1000 nodes; one run per solver/device by user request.',n=1000,nodes=1000000,pressure_coefficients=2000000,final_time=.02,repeats=1,pressure_rtol=1.e-10,warmup_final_time=1.e-6,runtime='HIP/ROCm',python=sys.version,numpy=np.__version__,cupy=cp.__version__,platform=platform.platform(),device_name=cp.cuda.runtime.getDeviceProperties(0)['name'].decode(),threads={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},source_revision=subprocess.check_output(['git','-C',str(a.checkout),'rev-parse','HEAD'],text=True).strip(),source_sha256={str(f.relative_to(a.checkout)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((a.checkout/'rkpm').glob('*.py'))},wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),timing='Same host, sequential single runs, one CPU thread. Original synchronized time-stepping/pressure intervals; setup and final reconstruction/transfer excluded. An observation-only wrapper logs progress every ten pressure solves; this small overhead is included. Display/other host activity not disabled.',order=[['cuda','fft-cg'],['cpu','fft-cg'],['cuda','fft-relaxation'],['cpu','fft-relaxation']])
write('protocol.json',metadata)
original=SpectralPressure.solve
state={}
def observed(self,*args,**kwargs):
 result=original(self,*args,**kwargs)
 state['pressure_steps']=state.get('pressure_steps',0)+1
 if state['pressure_steps']%10==0:
  caller=sys._getframe(1).f_locals
  record=dict(state,physical_time_before_update=float(caller.get('t',0.)),last_iterations=result['iterations'],last_residual=result['residual'],elapsed_wall=time.perf_counter()-state['start_wall'])
  write('progress.json',record);print(json.dumps(record),flush=True)
 return result
SpectralPressure.solve=observed
rows=[]
try:
 for device,solver in metadata['order']:
  state.clear();state.update(device=device,solver=solver,phase='warmup',start_wall=time.perf_counter(),pressure_steps=0)
  write('progress.json',state)
  warm=displacement(n=1000,final_time=metadata['warmup_final_time'],solver=solver,device=device)
  assert warm['max_pressure_residual']<2.e-10 and warm['max_cell_balance']<1.e-9 and warm['max_water_mass_error']<1.e-11
  write(f'warmup_{device}_{solver}.json',{k:v for k,v in warm.items() if not isinstance(v,np.ndarray)})
  del warm
  state.clear();state.update(device=device,solver=solver,phase='measured',start_wall=time.perf_counter(),pressure_steps=0)
  write('progress.json',state);print('START',device,solver,flush=True)
  result=displacement(n=1000,final_time=.02,solver=solver,device=device)
  arrays={k:v for k,v in result.items() if isinstance(v,np.ndarray)}
  np.savez_compressed(out/f'fields_{device}_{solver}.npz',**arrays)
  row={k:v for k,v in result.items() if not isinstance(v,np.ndarray)}
  row['passed']=bool(row['max_pressure_residual']<2.e-10 and row['max_cell_balance']<1.e-9 and row['max_water_mass_error']<1.e-11 and abs(row['history'][-1]['time']-.02)<1.e-14)
  write(f'result_{device}_{solver}.json',row)
  assert row['passed']
  rows.append(row);write('completed-cases.json',rows)
  print('COMPLETE',device,solver,row['runtime_seconds'],row['steps'],flush=True)
  del arrays,result
  cp.get_default_memory_pool().free_all_blocks()
 # Compare complete fields across all solvers/devices at identical final time.
 reference=np.load(out/'fields_cpu_fft-cg.npz');comparisons=[]
 for device,solver in metadata['order']:
  with np.load(out/f'fields_{device}_{solver}.npz') as f:
   saturation=float(np.max(abs(f['saturation']-reference['saturation'])))
   pressure=float(np.max(abs(f['pressure']-reference['pressure'])))
  comparisons.append(dict(device=device,solver=solver,saturation_difference=saturation,pressure_difference=pressure))
  assert saturation<1.e-8 and pressure<1.e-7
 reference.close()
 write('summary.json',dict(passed=True,rows=rows,comparisons=comparisons,verification_category='implementation'))
 write('progress.json',dict(phase='complete',passed=True))
 print('FULL IMPES COMPLETE',flush=True)
except Exception as error:
 write(f'failed_{time.time_ns()}.json',dict(passed=False,error=repr(error),traceback=traceback.format_exc(),state=state,completed_cases=len(rows)))
 write('progress.json',dict(phase='failed',error=repr(error),state=state));raise
