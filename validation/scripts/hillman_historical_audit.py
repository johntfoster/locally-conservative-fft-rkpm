"""Audit archived hardware evidence against its recorded historical sources.

Does not change archives or claim hardware results for the current worktree.
"""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import check_hamilton_evidence as small
import check_scaling_evidence as scaling
import check_full_impes_evidence as impes
rev='1b1493a880621f83b1dac4b8dc2e7d516112ebf1'
metadata=[json.loads((ROOT/small.ARCHIVE/'results/comparison-01/periodic_flow_cpu.json').read_text()),
          json.loads((ROOT/scaling.ARCHIVE/'pressure-01/protocol.json').read_text()),
          json.loads((ROOT/impes.ARCHIVE/'run-01/protocol.json').read_text())]
assert metadata[0]['git_revision']==metadata[2]['source_revision']==rev
files=set().union(*(m['source_sha256'] for m in metadata))
results={}
with tempfile.TemporaryDirectory(prefix='rkpm-historical-audit-') as temp:
 p=Path(temp); (p/'validation').mkdir(); (p/'validation'/'hardware').symlink_to(ROOT/'validation'/'hardware',target_is_directory=True)
 (p/'experiments').symlink_to(ROOT/'experiments',target_is_directory=True)
 for name in files:
  dest=p/name; dest.parent.mkdir(parents=True,exist_ok=True)
  dest.write_bytes(subprocess.check_output(['git','show',f'{rev}:{name}'],cwd=ROOT))
 for name,operation in [('small',lambda:small.check(p)),('scaling',lambda:scaling.check(p,verify_fields=True)),('full_impes',lambda:impes.check(p,verify_fields=True))]:
  try:
   value=operation();results[name]={'status':'pass'}
   if name=='small': results[name]['max_saturation_difference']=value[3]
  except Exception as e: results[name]={'status':'fail','exception':repr(e)}
 obj={'historical_revision':rev,'current_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
      'current_hash_mismatches':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for m in metadata for name,digest in m['source_sha256'].items() if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest},
      'audit_source_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['scripts/check_hamilton_evidence.py','scripts/check_scaling_evidence.py','scripts/check_full_impes_evidence.py','validation/scripts/hillman_historical_audit.py']},
      'command':'python3 validation/scripts/hillman_historical_audit.py', 'field_check':'full field verification enabled for scaling and full trajectory', 'results':results,
      'limitation':'Historic source verification; no current-source hardware execution or performance evidence.'}
 out=ROOT/'validation'/'hillman_historical_audit_2026-11-03.json';out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
 if any(item['status']!='pass' for item in results.values()): sys.exit(1)
