"""Untimed independent output audit of completed aggregate.
No generated candidate code is used as the reference.
"""
import argparse,hashlib,json,os,pathlib,struct,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
E=ROOT/'experiments';V=E/'firin-native-v110';O=E/'firin-native-v130'
sys.path.insert(0,str(O))
from verify_pins import verify
sys.path.insert(0,str(V))
from fixtures import NAMES
from support import pack,run
sys.path.insert(0,str(E/'firin-native-v108'))
from test_v108 import powers,oracle,source,apply,compose,MASK
def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def gf2_ref_hashes():
    f=powers()
    # Inverse of the original three xor-shifts, in reverse order.
    def inverse(x):
        for s in (17,34):x^=(x<<s)&MASK
        for s in (7,14,28,56):x^=x>>s
        for s in (13,26,52):x^=(x<<s)&MASK
        return x
    b=[[inverse(1<<j) for j in range(64)]]
    for _ in range(63):b.append(compose(b[-1],b[-1]))
    for i in range(64):
        for j in range(64):assert apply(f[i],b[i][j])==1<<j
    c='#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n/* generated exact GF2 matrix powers, no profile */\n#include <stdint.h>\n'
    rs='// generated exact GF2 matrix powers, no profile\n'
    for name,table in [('FWD',f),('INV',b)]:
        c+=f'static const uint64_t {name}[64][64]={{\n'+',\n'.join('{'+','.join(f'UINT64_C(0x{x:016x})' for x in row)+'}' for row in table)+'};\n'
        rs+=f'static {name}:[[u64;64];64]=[\n'+',\n'.join('['+','.join(f'0x{x:016x}' for x in row)+']' for row in table)+'];\n'
    return [sha_bytes(c.encode()+(V/'gf2_ref.c').read_bytes()),
            sha_bytes(rs.encode()+(V/'gf2_ref.rs').read_bytes()),
            sha_bytes(source(False).encode())]
def audit(report):
    verify()
    assert len(report['classical_rows'])==774 and len(report['gf2_rows'])==30
    groups={}
    for row in report['classical_rows']:
        name=row['case'];assert name in NAMES and name!='empty'
        key=(name,tuple(row['input']))
        value=groups.setdefault(key,{'checksum':row['checksum'],'bootstraps':set()})
        assert value['checksum']==row['checksum']
        assert row['bootstrap'] not in value['bootstraps']
        value['bootstraps'].add(row['bootstrap'])
    assert len(groups)==387 and all(v['bootstraps']=={'gcc','clang'} for v in groups.values())
    with tempfile.TemporaryDirectory() as tmp:
        exe=pathlib.Path(tmp)/'reference'
        for case,name in enumerate(NAMES):
            if name=='empty':continue
            rows=[(words,v['checksum']) for (n,words),v in groups.items() if n==name]
            assert len(rows)==3
            subprocess.run(['gcc','-O3','-march=native','-x','c','-std=c17',
                            f'-DCASE={case}',V/'reference.c','-DORDINARY','-o',exe],check=True,timeout=120)
            for words,checksum in rows:
                assert run(exe,pack(list(words)),False).hex()==checksum,(name,words)
    pows=powers();gf={}
    for row in report['gf2_rows']:
        data=bytes.fromhex(row['input']);n,i,x=struct.unpack('<3Q',data)
        assert i==0 and row['n']==str(n)
        expected=pack([oracle(pows,n,x)]).hex()
        assert expected==row['checksum']
        boot=gf.setdefault(n,set());assert row['bootstrap'] not in boot;boot.add(row['bootstrap'])
    assert len(gf)==15 and all(v=={'gcc','clang'} for v in gf.values())
    assert report['gf2_reference_hashes']==gf2_ref_hashes(),'generated GF2 reference hash mismatch'
    return {'classical_unique':len(groups),'gf2_unique':len(gf),'report_rows':804,'gf2_reference_hashes_verified':3}
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=pathlib.Path,required=True);p.add_argument('--head',required=True)
    p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
    report=json.loads(a.input.read_text());assert report['head']==a.head
    result={'head':a.head,'aggregate_sha256':sha_bytes(a.input.read_bytes()),**audit(report)}
    a.output.write_text(json.dumps(result,indent=2))
    print('V130_CHECKSUM_AUDIT',json.dumps(result),flush=True)
if __name__=='__main__':main()
