"""Combined floor and GF2 flags must preserve unrelated emitted binaries.
Independent ordinary and timed checksum checks on frozen historical inputs."""
import json,os,pathlib,struct,subprocess,sys,tempfile
from test_v116 import build,pack,expected as floor_expected
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected as gf2_expected
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from fixtures import fixture
from support import run,digest
FLOOR=['--floor-v116-period-adapt8','--floor-v116-period-adapt12','--floor-v116-period-cost12']
GF=['--gf2-fuse-v116','--gf2-fuse-wide-v116','--gf2-fuse-group-v116','--gf2-fuse-sparse-v116','--gf2-field4-v116','--gf2-field8-v116','--gf2-field8-mask-v116']
def main():
    floors=[r for r in json.loads((R/'frozen_v110_regressions.json').read_text())['rows'] if r['case']!='ssa_mem_128']
    gfrows=json.loads((R/'frozen_v110_gf2_inputs.json').read_text())['rows']
    assert len(floors)==3 and len(gfrows)==15
    pows=powers();checks=equal=0;rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,timed):
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,'--auto-v109',*flags,*(['--bench-kernel'] if timed else [])],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex
        for record in floors:
            src.write_text(fixture(record['case']))
            data=bytes.fromhex(record['input']);v=struct.unpack('<5Q',data)
            want=pack((floor_expected(v[0],0,*v[1:],0,0)[-1],))
            for fl in FLOOR:
                for timed in (False,True):
                    a=comp('a',[fl],timed)
                    for gf in GF:
                        b=comp('b',[fl,gf],timed)
                        assert a.read_bytes()==b.read_bytes(),(record['case'],fl,gf,timed)
                        equal+=1;run(b,data,timed,want);checks+=1
                        rows.append({'case':record['case'],'n':record['n'],'floor':fl,'gf':gf,'timed':timed,'sha256':digest(b)})
        for copies in (1,2,8):
            src.write_text(source(copies,multi=False))
            for gf in GF:
                for timed in (False,True):
                    a=comp('a',[gf],timed)
                    for fl in FLOOR:
                        b=comp('b',[gf,fl],timed)
                        assert a.read_bytes()==b.read_bytes(),(copies,fl,gf,timed)
                        equal+=1
                        for record in gfrows:
                            data=bytes.fromhex(record['input']);v=struct.unpack('<3Q',data)
                            want=pack((gf2_expected(pows,copies,*v)[0],))
                            run(b,data,timed,want);checks+=1
                        rows.append({'copies':copies,'floor':fl,'gf':gf,'timed':timed,'sha256':digest(b)})
    assert equal==252 and checks==2016,(equal,checks)
    print('V116_COMBINED',checks,'PASS',equal,'byte_equal',flush=True)
    (R/'combined_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','cc'),'checks':checks,'byte_equal':equal,'rows':rows},indent=2))
if __name__=='__main__':main()
