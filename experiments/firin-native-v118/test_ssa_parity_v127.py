"""R10 pure repeated SSA XOR parity emitted-code verification."""
import pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
BASE=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
OPT='--ssa-parity-v127'
STATS=OPT+'-stats'
HEAD='let n=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdefg')+'let t=n\n'
BODY='set t=t^(((a*b)+(c*d))^((e*f)+(g*n)))\n'
TAIL='write64 t\nwrite64 n\nexit 0\n'
def main():
    rng=random.Random(127127);checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for count in (0,1,2,3,7,8,9,32,33,128,129,256):
            text=HEAD+BODY*count+TAIL
            ex,log=comp('candidate',[*BASE,OPT,STATS],text);base,_=comp('base',BASE,text)
            if count>=2:assert f'V127_SSA_PARITY sites=1 removed={count-count%2}'.encode() in log,log
            else:
                assert b'V127_SSA_PARITY sites=0' in log and ex.read_bytes()==base.read_bytes(),log
                equal+=1
            for j in range(64):
                v=tuple(rng.getrandbits(64) for _ in range(8));n,a,b,c,d,e,f,g=v
                term=((a*b+c*d)&MASK)^((e*f+g*n)&MASK)
                want=pack((n^term if count%2 else n,n))
                for exe in (ex,base):
                    q=subprocess.run([exe],input=pack(v),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,want,b''),(count,v,exe,q)
                checks+=1
        for text in (HEAD+BODY+'set a=a+1\n'+BODY+TAIL,
                     HEAD+'set t=t^(t+a)\n'*2+TAIL,
                     HEAD+'set t=t^(a%b)\n'*2+TAIL,
                     HEAD+BODY+BODY.replace('a*b','a*c')+TAIL):
            a,_=comp('a',BASE,text);b,log=comp('b',[*BASE,OPT,STATS],text)
            assert b'V127_SSA_PARITY sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
        a,_=comp('a',['--no-opt'],HEAD+BODY*8+TAIL)
        b,log=comp('b',['--no-opt',OPT,STATS],HEAD+BODY*8+TAIL)
        assert b'V127_SSA_PARITY sites=0' in log and a.read_bytes()==b.read_bytes(),log
        equal+=1
        print('V127_SSA_PARITY_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
