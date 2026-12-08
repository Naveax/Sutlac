"""V82 two-key virtual memory: independent concrete-array oracle and effect parity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v81'))
import test_v81
import test_inherited
MASK=(1<<64)-1
BASE='array x[16]\narray y[16]\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet t=0\n'
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v82.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(count):
    return BASE+'set x[a]=c\nset y[b]=d\n'+('set t=(t+x[a])^x[a]\nset y[b]=c\nset t=t+y[b]\nset x[b]=d\nset t=t^x[a]\n'*count)+'write64 t\nexit 0\n'
def oracle(count,a,b,c,d):
    x,y=[0]*16,[0]*16;x[a]=c;y[b]=d;t=0
    for _ in range(count):
        t=((t+x[a])&MASK)^x[a];y[b]=c;t=(t+y[b])&MASK;x[b]=d;t^=x[a]
    return t
def original_fixture(count):
    # Byte-for-byte V80 SSA memory source, including all eight input words.
    source='array x[16]\narray y[16]\nlet n=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdefg')+'let t=n\nset x[a]=c\nset y[b]=d\n'
    return source+('set t=(t+x[a])^x[a]\nset y[b]=e\nset t=t+y[b]\nset x[b]=f\nset t=t^x[a]\n'*count)+'write64 t\nexit 0\n'
def original_oracle(count,n,a,b,c,d,e,f,g):
    x,y=[0]*16,[0]*16;x[a]=c;y[b]=d;t=n
    for _ in range(count):
        t=((t+x[a])&MASK)^x[a];y[b]=e;t=(t+y[b])&MASK;x[b]=f;t^=x[a]
    return t
def parse(raw):
    m=re.fullmatch(rb'SSA_VIRTUAL accepted=([01]) baseline_slots=(\d+) candidate_slots=(\d+) loads=(\d+) stores=(\d+) guards=(\d+) selects=(\d+) forwarded=(\d+)\n',raw)
    assert m,raw
    v=list(map(int,m.groups()))
    assert not v[0] or v[2]<=v[1]
    return v
def main():
    test_v81.main()
    rng=random.Random(82082);checks=math=accepted=eliminated=0
    for _ in range(10000):
        keys=[rng.randrange(16),rng.randrange(16)];arr=[0]*16;values=[0,0];stamps=[0,0]
        for j in range(1,65):
            k=rng.randrange(2);o=1-k
            if rng.randrange(2):
                v=rng.getrandbits(64);arr[keys[k]]=values[k]=v;stamps[k]=j
            else:
                v=values[o] if stamps[o]>stamps[k] and keys[o]==keys[k] else values[k]
                assert v==arr[keys[k]];math+=1
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(source,modes=None):
            nonlocal accepted,eliminated
            src.write_text(source);out=[];report=None
            modes=modes or [[],['--no-opt'],['--ssa-memory'],['--ssa-virtual','--ssa-virtual-stats']]
            for j,flags in enumerate(modes):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                if '--ssa-virtual-stats' in flags:
                    report=parse(q.stderr);accepted+=report[0]
                    if report[0]:eliminated+=report[3]+report[4]
                    elif j==3:assert ex.read_bytes()==out[2].read_bytes()
                else:assert not q.stderr,q.stderr
                out.append(ex)
            return out,report
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        for count in (1,2,8,32,128):
            bins,v=compile_modes(fixture(count))
            assert v[0] and v[5]<=3,(count,v)
            if count==128:assert bins[3].stat().st_size<bins[2].stat().st_size
            for i in range(128):
                a=rng.randrange(16);b=a if i%2 else rng.randrange(16);c,d=[rng.getrandbits(64) for _ in range(2)]
                check(bins,struct.pack('<4Q',a,b,c,d),0,struct.pack('<Q',oracle(count,a,b,c,d)))
            for a,b in ((16,0),(0,16),(MASK,MASK)):
                check(bins,struct.pack('<4Q',a,b,7,9),76,b'')
        for count in (1,8,32,128):
            bins,v=compile_modes(original_fixture(count))
            for j in range(64):
                a=rng.randrange(16);b=a if j%2 else rng.randrange(16)
                words=[rng.getrandbits(64),a,b,*[rng.getrandbits(64) for _ in range(5)]]
                check(bins,struct.pack('<8Q',*words),0,struct.pack('<Q',original_oracle(count,*words)))
            for a,b in ((16,0),(0,16)):
                check(bins,struct.pack('<8Q',19,a,b,1,2,3,4,5),76,b'')
        for _ in range(64):
            lines=BASE;ops=[]
            for j in range(36):
                arr=rng.choice('xy');key=rng.choice('ab')
                if rng.randrange(2):
                    v=rng.choice('cdt');lines+=f'set {arr}[{key}]={v}\n';ops.append(('s',arr,key,v))
                else:
                    lines+=f'set t=t+{arr}[{key}]\n';ops.append(('l',arr,key,'t'))
            bins,_=compile_modes(lines+'write64 t\nexit 0\n')
            for j in range(8):
                a=rng.randrange(16);b=a if j%2 else rng.randrange(16);c,d=[rng.getrandbits(64) for _ in range(2)]
                env=dict(a=a,b=b,c=c,d=d,t=0);mem={k:[0]*16 for k in 'xy'}
                for op,arr,key,v in ops:
                    if op=='s':mem[arr][env[key]]=env[v]
                    else:env['t']=(env['t']+mem[arr][env[key]])&MASK
                check(bins,struct.pack('<4Q',a,b,c,d),0,struct.pack('<Q',env['t']))
        bins,v=compile_modes(BASE+'set x[a]=c\nset x[b]=d\nset t=x[c]\nwrite64 t\nexit 0\n')
        assert not v[0] and v[2]==0xffffffff,v
        check(bins,struct.pack('<4Q',0,1,2,9),0,struct.pack('<Q',0))
        bins,v=compile_modes(BASE+'set t=x[a]\nwrite64 t\nset x[b]=c\nwrite64 c\nexit 0\n')
        check(bins,struct.pack('<4Q',0,16,7,9),76,struct.pack('<Q',0))
        check(bins,struct.pack('<4Q',16,0,7,9),76,b'')
        check(bins,struct.pack('<4Q',0,1,7,9),0,struct.pack('<2Q',0,7))
        bins,_=compile_modes(BASE+'set x[a]=c\nset t=x[b]\nwrite64 t\nexit 0\n')
        check(bins,struct.pack('<4Q',3,3,7,9),0,struct.pack('<Q',7))
        check(bins,struct.pack('<4Q',3,4,7,9),0,struct.pack('<Q',0))
        bins,_=compile_modes(BASE+'set x[a]=c\nset a=a+1\nset x[a]=d\nset t=x[b]\nwrite64 t\nexit 0\n')
        check(bins,struct.pack('<4Q',3,3,7,9),0,struct.pack('<Q',7))
        check(bins,struct.pack('<4Q',3,4,7,9),0,struct.pack('<Q',9))
        for flag in ('--no-opt','--no-reg-direct','--no-ssa-forward'):
            bins,_=compile_modes(fixture(8),[['--ssa-memory',flag],['--ssa-virtual',flag]])
            assert bins[0].read_bytes()==bins[1].read_bytes(),flag
        assert accepted and eliminated
    print('V82_VIRTUAL_REPORT',math,'symbolic alias comparisons,',checks,'native cases,',accepted,'accepted programs,',eliminated,'virtual accesses PASS')
if __name__=='__main__':main()
