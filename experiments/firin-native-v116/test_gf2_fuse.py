"""Adjacent GF2 composition: independent matrix oracle and observable-state guards."""
import os,pathlib,random,subprocess,sys,tempfile
from test_v116 import build,pack,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
def main():
    mode=os.getenv('GF2_FUSE_MODE','--gf2-fuse-v116')
    assert mode in ('--gf2-fuse-v116','--gf2-fuse-wide-v116','--gf2-fuse-group-v116','--gf2-fuse-sparse-v116')
    rng=random.Random(116800);pows=powers();checks=equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'cc';old=p/'old';build(cc);build(old,115);src=p/'case.stc'
        def comp(compiler,label,flags):
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for copies in (1,2,3,4,7,8,9):
            src.write_text(source(copies))
            ex,log=comp(cc,'new',[mode,'--gf2-fuse-v116-stats','--gf2-near-v116-stats'])
            assert f'GF2_FUSE groups={int(copies>1)} removed={min(copies,8)-1}'.encode() in log,log
            ns=[0,1,2,31,32,255,256,257,32749,32768,1<<20,1<<63,MASK-1,MASK,0x5555555555555555]
            ns.extend(rng.getrandbits(64) for _ in range(64))
            if mode!='--gf2-fuse-v116':
                sites=int(copies>1) if mode=='--gf2-fuse-group-v116' else (2 if copies==9 else 1)
                assert f'V116_GF2_NEAR sites={sites} bytes={28672 if sites else 0}'.encode() in log,log
                if mode=='--gf2-fuse-group-v116' and copies==1:
                    baseline,_=comp(cc,'single-baseline',['--auto-v109'])
                    assert ex.read_bytes()==baseline.read_bytes(),'group-only single loop changed'
                    equal+=1
                if copies in (1,8):
                    # Exercise all correction residues, both edges, fused
                    # offsets outside the old band, and every exponent band.
                    ns.extend((1<<k)+d for k in range(9,64) for d in (-257,-256,-255,-249,-152,-33,-32,31,32,151,248,249,255,256))
                    ns.extend((1<<k)+d for k in range(8,61) for d in (-32,-31,-19,31,32))
                    ns=list(dict.fromkeys(ns))
            for n in ns:
                for i in (0,1,n,MASK,rng.getrandbits(64)):
                    for x in (0,MASK,rng.getrandbits(64)):
                        v=(n,i,x);want=pack(expected(pows,copies,*v))
                        q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,want,b''),(copies,v,q,want)
                        checks+=1
            for flags in ([],['--auto-v109'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,_=comp(cc,'newbin',flags)
                assert a.read_bytes()==b.read_bytes(),flags;equal+=1
            for flags in (['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,log=comp(cc,'newbin',[*flags,mode,'--gf2-fuse-v116-stats'])
                assert b'GF2_FUSE groups=0 removed=0' in log and a.read_bytes()==b.read_bytes(),(flags,log);equal+=1
        original=source(2)
        for program in (original.replace('set i=0','write64 x\nset i=0'),original.replace('set i=0','set i=1'),original.replace('set i=0','set x=x^n\nset i=0'),original.replace('set i=0','set n=n+1\nset i=0')):
            src.write_text(program);a,_=comp(old,'ref',['--no-opt']);b,log=comp(cc,'candidate',[mode,'--gf2-fuse-v116-stats','--gf2-near-v116-stats'])
            assert b'GF2_FUSE groups=0 removed=0' in log,log
            for n in (0,1,7,127,257):
                v=(n,0,rng.getrandbits(64))
                x,y=[subprocess.run([z],input=pack(v),capture_output=True,timeout=5) for z in (a,b)]
                assert (x.returncode,x.stdout,x.stderr)==(y.returncode,y.stdout,y.stderr),(v,x,y)
                checks+=1
        print('GF2_FUSE_NATIVE',mode,checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
