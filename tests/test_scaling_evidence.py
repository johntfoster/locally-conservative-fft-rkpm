"""Check real archived million-node evidence and fail closed on corrupted inputs."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from check_scaling_evidence import ARCHIVE, EXPERIMENT, check
from historical_sources import historical_bytes, historical_tree


def test_actual_scaling_fields(tmp_path):
    recorded=json.loads((ROOT/ARCHIVE/'pressure-01/protocol.json').read_text())
    protocol,rows=check(historical_tree(tmp_path,recorded['source_sha256']),verify_fields=True)
    assert max(protocol['grids'])**2 == 1_000_000
    assert len(rows)==20


@pytest.fixture
def evidence(tmp_path):
    def copy(source,destination):
        if str(source).endswith('.npz'):
            try:
                return os.link(source,destination)
            except OSError:  # tmp_path on another filesystem (e.g. the dev container)
                pass
        return shutil.copy2(source,destination)
    shutil.copytree(ROOT/ARCHIVE,tmp_path/ARCHIVE,copy_function=copy)
    for name in ('run.py','audit_fields.py'):
        target=tmp_path/EXPERIMENT/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/EXPERIMENT/name,target)
    protocol=json.loads((tmp_path/ARCHIVE/'pressure-01/protocol.json').read_text())
    for name in protocol['source_sha256']:
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(historical_bytes(name))
    return tmp_path


@pytest.mark.parametrize('corruption',['source','median','failed','field','missing'])
def test_reject_corruption(evidence,corruption):
    raw=evidence/ARCHIVE/'pressure-01'
    if corruption=='source':
        (evidence/'rkpm/fft.py').write_text('corrupted source\n')
    elif corruption in ('field','missing'):
        path=raw/'fields_1000_cuda_cg.npz'
        path.unlink()  # Never modify the shared original inode.
        if corruption=='field':path.write_bytes(b'corrupted field')
    else:
        path=raw/'summary.json';data=json.loads(path.read_text())
        if corruption=='median':data['rows'][0]['runtime_median'] *= 2
        else:data['passed']=False
        path.write_text(json.dumps(data))
        # Independently exercise semantic checks beyond transport hash identity.
        audit=raw/'field-audit.json';record=json.loads(audit.read_text())
        record['sha256']['summary.json']=hashlib.sha256(path.read_bytes()).hexdigest()
        audit.write_text(json.dumps(record))
    with pytest.raises((AssertionError,FileNotFoundError)):
        check(evidence)
