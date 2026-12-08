"""Exact near-power GF2 table, independent matrix oracle, explicit modes preserved."""
import os,pathlib,random,subprocess,sys,tempfile
from test_v116 import build,pack,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
def main():
    mode=os.getenv('GF2_NEAR_MODE','--gf2-near-v116')
    assert mode in ('--gf2-near-v116','--gf2-near-shared-v116','--gf2-near-cmov-v116','--gf2-near-window-v116','--gf2-near-compact4-v116','--gf2-near-compact4-window-v116','--gf2-near-compact8-v116','--gf2-near-unroll4-v116','--gf2-near-unroll8-v116')
    table_bytes=3584 if 'compact8' in mode else 7168 if 'compact4' in mode else 28672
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
            ex,log=comp(cc,'new',[mode,'--gf2-near-v116-stats'])
            assert f'V116_GF2_NEAR sites={1 if mode=="--gf2-near-v116" else copies} bytes={table_bytes}'.encode() in log,log
            ns={0,1,255,256,257,32749,MASK,0x5555555555555555}
            for k in range(8,64):
                for d in (-33,-32,-31,-19,-1,0,1,31,32,33):
                    ns.add((1<<k)+d)
            ns.update(rng.getrandbits(64) for _ in range(64))
            # Cover every signed offset at every supported exponent for
            # the new compressed table, including all correction lengths.
            if copies==1 and ('compact' in mode or 'unroll' in mode):
                ns.update((1<<k)+d for k in range(8,64) for d in range(-32,32))
            for n in sorted(ns):
                for i in (0,1,n):
                    x=rng.getrandbits(64);v=(n,i,x)
                    q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,pack(expected(pows,copies,*v)),b''),(copies,v,q)
                    checks+=1
            for flags in ([],['--auto-v109'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,_=comp(cc,'newbin',flags)
                assert a.read_bytes()==b.read_bytes(),flags;equal+=1
            for flags in (['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,log=comp(cc,'newbin',[*flags,mode,'--gf2-near-v116-stats'])
                assert b'V116_GF2_NEAR sites=0 bytes=0' in log and a.read_bytes()==b.read_bytes(),(flags,log);equal+=1
        print('GF2_NEAR_NATIVE',mode,checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
