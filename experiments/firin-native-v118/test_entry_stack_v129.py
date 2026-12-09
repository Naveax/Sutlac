"""R12 entry-stack buffer differential gate, no timing acceptance."""
import pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build
BASE=['--auto-v109','--startup-v107']
OPT='--entry-stack-v129'
STATS=OPT+'-stats'
CASES=('let a=input64\nwrite64 a\nexit 0\n',
       'let a=input64\nlet b=input64\nwrite64 a+b\nwrite64 b\nexit 0\n',
       'let a=input64\nlet b=input64\nlet c=input64\nwrite64 (a^b)*c\nexit 0\n',
       'let a=input64\nwrite64 7\nwrite64 a\nexit a\n',
       'write64 7\nexit 0\n','exit 0\n',
       'let a=input64\nlet i=0\nwhile i<a\nset i=i+1\nend\nwrite64 i\nexit 0\n')
MASK=(1<<64)-1
EDGE_WORDS=(0,1,255,256,1<<63,MASK-1,MASK)
# plan_timer permits a single final LOAD/WRITE + literal EXIT only.
TIMED_ERRORS={1:b'unsupported bench-kernel control or I/O',
              2:b'bench-kernel requires final local write and literal exit',
              3:b'bench-kernel requires final local write and literal exit',
              4:b'bench-kernel requires final local write and literal exit',
              5:b'bench-kernel requires final local write and literal exit'}
def oracle(i,words):
    a=words[0]
    if i==0:return 0,(a,)
    if i==1:
        b=words[1]
        return 0,((a+b)&MASK,b)
    if i==2:
        b,c=words[1:]
        return 0,(((a^b)*c)&MASK,)
    if i==3:return a&255,(7,a)
    raise ValueError(i)
def expected_io(i,data):
    if i==4:return (0,(7).to_bytes(8,'little'),b'')
    if i==5:return (0,b'',b'')
    width=(1,2,3,1,0,0,1)[i]
    if len(data)<8*width:return (74,b'',b'')
    words=tuple(int.from_bytes(data[k:k+8],'little') for k in range(0,8*width,8))
    if i==6:code,out=0,(words[0],)
    else:code,out=oracle(i,words)
    return code,b''.join(w.to_bytes(8,'little') for w in out),b''
def main():
    rng=random.Random(129129);checks=equal=oracle_checks=io_checks=rejected=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text,error=None):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            if error is not None:
                assert q.returncode==1 and error in q.stderr and not q.stdout and not ex.exists(),q
            else:assert q.returncode==0 and ex.is_file(),q.stderr
            return ex,q.stderr
        for i,text in enumerate(CASES):
            base,_=comp('base',BASE,text);ex,log=comp('new',[*BASE,OPT,STATS],text)
            assert f'V129_ENTRY_STACK sites={int(i<4)}'.encode() in log,log
            if i>=4:assert base.read_bytes()==ex.read_bytes();equal+=1
            for length in range(25):
                for _ in range(4):
                    data=rng.randbytes(length) if i!=6 else (length%8).to_bytes(8,'little')[:length]
                    a=subprocess.run([base],input=data,capture_output=True,timeout=5)
                    b=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr),(i,data,a,b)
                    checks+=1
                    want=expected_io(i,data)
                    for got in (a,b):
                        assert (got.returncode,got.stdout,got.stderr)==want,(i,data,got,want)
                        io_checks+=1
            if i<4:
                width=(1,2,3,1)[i]
                for j in range(len(EDGE_WORDS)):
                    words=tuple(EDGE_WORDS[(j+k)%len(EDGE_WORDS)] for k in range(width))
                    data=b''.join(w.to_bytes(8,'little') for w in words)
                    code,outputs=oracle(i,words)
                    want=(code,b''.join(w.to_bytes(8,'little') for w in outputs),b'')
                    for exe in (base,ex):
                        got=subprocess.run([exe],input=data,capture_output=True,timeout=5)
                        assert (got.returncode,got.stdout,got.stderr)==want,(i,words,exe,got,want)
                        oracle_checks+=1
                for exe in (base,ex):
                    with open('/dev/full','wb') as f:
                        q=subprocess.run([exe],input=b'\0'*24,stdout=f,stderr=subprocess.PIPE,timeout=5)
                        assert q.returncode==74 and not q.stderr
                checks+=1
            flags=['--no-opt']
            a,_=comp('a',flags,text);b,log=comp('b',[*flags,OPT,STATS],text)
            assert b'V129_ENTRY_STACK sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
            flags=[*BASE,'--bench-kernel'];error=TIMED_ERRORS.get(i)
            a,old_log=comp('a',flags,text,error)
            b,log=comp('b',[*flags,OPT,STATS],text,error)
            if error:
                assert old_log==log and not a.exists() and not b.exists(),(old_log,log)
                rejected+=1
            else:
                assert b'V129_ENTRY_STACK sites=0' in log and a.read_bytes()==b.read_bytes(),log
                equal+=1
        assert (checks,equal,oracle_checks,io_checks,rejected)==(704,12,56,1400,5)
        print('V129_ENTRY_STACK_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
        print('V129_ENTRY_STACK_ORACLE',oracle_checks,'PASS',flush=True)
        print('V129_ENTRY_STACK_IO_ORACLE',io_checks,'PASS',rejected,'timed_rejection_pairs',flush=True)
if __name__=='__main__':main()
