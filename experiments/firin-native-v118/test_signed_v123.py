"""R06 exact signed scalar emitter differential test, no timing claims."""
import os,pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
BASE=['--auto-v109','--gf2-fuse-sparse-v116']
OPT='--gf2-signed-v123'
STATS=OPT+'-stats'

def main():
    rng=random.Random(123123);pows=powers();checks=equal=eligible=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for copies in (1,2,8,9):
            text=source(copies)
            base,_=comp('base',BASE,text)
            ex,log=comp('candidate',[*BASE,OPT,STATS],text)
            assert f'V123_SIGNED sites={2 if copies==9 else 1}'.encode() in log,log
            assert ex.read_bytes()!=base.read_bytes()
            ns={0,1,255,256,257,32749,MASK,MASK-1,MASK-33,1<<63,(1<<63)-1,
                0x5555555555555555,0xaaaaaaaaaaaaaaaa,0x0f0f0f0f0f0f0f0f}
            for k in range(8,64):
                ns.update((1<<k)+d for d in (-257,-256,-33,-1,0,1,33,255,256)
                          if 0<=(1<<k)+d<=MASK)
            ns.update(rng.getrandbits(64) for _ in range(128))
            # Non-near, forward, mixed sign examples of varying runs.
            for k in range(10,56):
                ns.add((0xff<<k)|0x5a7)
            for n in sorted(ns):
                for i in (0,1,n,MASK,rng.getrandbits(64)):
                    x=rng.getrandbits(64);args=(n,i,x)
                    want=(0,pack(expected(pows,copies,*args)),b'')
                    for exe in (ex,base):
                        q=subprocess.run([exe],input=pack(args),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==want,(copies,args,exe,q,want)
                    checks+=1
                    if copies==1 and n>i:
                        d=n-i
                        k=d.bit_length()-1
                        near=(k>=8 and (d-(1<<k)<=255 or (k<63 and (1<<(k+1))-d<=256)))
                        a=d>>1;b=d+a
                        if 256<d<1<<63 and not near and 8<=d.bit_count()<=32 and a&(a^b):
                            eligible+=1
            for flags in ([],['--auto-v109'],['--gf2-v108'],['--gf2-window-v111=4'],
                          ['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],
                          ['--gf2-field-gfni-v122'],['--no-opt'],[*BASE,'--no-opt']):
                x,_=comp('old',flags,text)
                y,log=comp('new',[*flags,OPT,STATS],text)
                assert b'V123_SIGNED sites=0' in log and x.read_bytes()==y.read_bytes(),(flags,log)
                equal+=1
        assert eligible>0
    print('V123_SIGNED_NATIVE',checks,'PASS',equal,'byte_equal',eligible,'eligible_inputs',flush=True)
if __name__=='__main__':main()
