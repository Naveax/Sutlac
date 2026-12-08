"""Exact near-power GF2 table, independent matrix oracle, explicit modes preserved."""
import os,pathlib,random,subprocess,sys,tempfile
from test_v116 import build,pack,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
def main():
    mode=os.getenv('GF2_NEAR_MODE','--gf2-near-v116')
    assert mode in ('--gf2-near-v116','--gf2-near-shared-v116','--gf2-near-cmov-v116','--gf2-near-window-v116','--gf2-near-compact4-v116','--gf2-near-compact4-window-v116','--gf2-near-compact8-v116','--gf2-near-unroll4-v116','--gf2-near-unroll8-v116','--gf2-field4-v116','--gf2-field8-v116','--gf2-field8-mask-v116','--gf2-matrix-near-v117','--gf2-matrix2-near-v117','--gf2-matrix-hybrid-v117')
    table_bytes=3584 if 'compact8' in mode else 7168 if 'compact4' in mode else 28672
    matrix=mode.startswith('--gf2-matrix')
    matrix_bytes=106496 if 'matrix2' in mode else 163840 if 'hybrid' in mode else 212992
    field='--gf2-field' in mode
    field_bytes=4096 if 'field4' in mode else 32768
    rng=random.Random(116600);pows=powers();checks=equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'cc';old=p/'old';build(cc);build(old,115);src=p/'case.stc'
        def comp(compiler,label,flags):
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for copies in (1,2,8):
            src.write_text(source(copies))
            ex,log=comp(cc,'new',[mode,'--gf2-near-v116-stats','--gf2-field-v116-stats','--gf2-matrix-near-v117-stats'])
            if matrix:
                assert f'GF2_MATRIX sites={copies} bytes={matrix_bytes}'.encode() in log,log
                assert b'V116_GF2_NEAR sites=0 bytes=0' in log,log
            else:assert f'V116_GF2_NEAR sites={1 if mode=="--gf2-near-v116" else copies} bytes={table_bytes}'.encode() in log,log
            if field:assert f'GF2_FIELD sites={copies} table_bytes={field_bytes} masked={int("mask" in mode)}'.encode() in log,log
            ns={0,1,255,256,257,32749,MASK,0x5555555555555555}
            for k in range(8,64):
                for d in (-33,-32,-31,-19,-1,0,1,31,32,33):
                    ns.add((1<<k)+d)
            ns.update(rng.getrandbits(64) for _ in range(64))
            # Cover every signed offset at every supported exponent for
            # the new compressed table, including all correction lengths.
            if copies==1 and ('compact' in mode or 'unroll' in mode):
                ns.update((1<<k)+d for k in range(8,64) for d in range(-32,32))
            if matrix:
                ns.update((1<<k)+d for k in range(9,64) for d in (-257,-256,-255,-241,-240,-239,-152,-33,-32,31,32,151,239,240,255,256))
                if copies==1:ns.update((1<<15)+d for d in range(-256,256))
            for n in sorted(ns):
                for i in (0,1,n):
                    x=rng.getrandbits(64);v=(n,i,x)
                    q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,pack(expected(pows,copies,*v)),b''),(copies,v,q)
                    checks+=1
            if (field or matrix) and copies==1:
                for n in (257,32749,1<<40,0x5555555555555555,0xf0f0f0f0f0f0f0f0,MASK-33):
                    for j in range(64):
                        v=(n,0,1<<j)
                        q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,pack(expected(pows,copies,*v)),b''),(mode,v,q)
                        checks+=1
            for flags in ([],['--auto-v109'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,_=comp(cc,'newbin',flags)
                assert a.read_bytes()==b.read_bytes(),flags;equal+=1
            for flags in (['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,log=comp(cc,'newbin',[*flags,mode,'--gf2-near-v116-stats','--gf2-field-v116-stats','--gf2-matrix-near-v117-stats'])
                assert b'V116_GF2_NEAR sites=0 bytes=0' in log and a.read_bytes()==b.read_bytes(),(flags,log);equal+=1
                assert b'GF2_FIELD sites=0 table_bytes=0 masked=0' in log,log
                assert b'GF2_MATRIX sites=0 bytes=0' in log,log
        print('GF2_NEAR_NATIVE',mode,checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
