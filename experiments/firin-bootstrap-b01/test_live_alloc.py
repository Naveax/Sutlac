"""Differential native gate for CFG-aware wide-local allocation."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_stack_locals import wide,fn,arr,MASK

def pack(*v):return struct.pack("<"+"Q"*len(v),*v)
def execute(exe,data):
    q=subprocess.run([exe],input=data,capture_output=True,timeout=10)
    assert not q.stderr,q.stderr
    return q.returncode,q.stdout

def make_random(rng):
    n=31
    initial=[rng.getrandbits(64) for _ in range(n)]
    lines=[f"let v{i}="+("input64" if i==0 else str(initial[i])) for i in range(n)]
    actions=[]
    for j in range(45):
        dst,l,r=[rng.randrange(n) for _ in range(3)]
        op=rng.choice(["+","-","*","^"])
        cond=rng.randrange(n)
        limit=rng.getrandbits(64)
        if j%3==0:
            lines += [f"if v{cond}<{limit}",f"set v{dst}=v{l}{op}v{r}","else",f"set v{dst}=v{r}","end"]
            actions.append((dst,l,r,op,cond,limit))
        else:
            lines.append(f"set v{dst}=v{l}{op}v{r}")
            actions.append((dst,l,r,op,None,0))
    selected=[rng.randrange(n) for _ in range(8)]
    lines += [f"write64 v{i}" for i in selected]+["exit 0"]
    def expected(x):
        v=initial.copy();v[0]=x
        for dst,l,r,op,cond,limit in actions:
            a,b=v[l],v[r]
            if cond is None or v[cond]<limit:
                v[dst]={"+":a+b,"-":a-b,"*":a*b,"^":a^b}[op]&MASK
            else:v[dst]=b
        return pack(*(v[i] for i in selected))
    return "\n".join(lines)+"\n",expected

def main():
    compiler=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xB016D42)
    builds=checks=0
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);src=t/"source.stc"
        outs=[t/x for x in ("scalar","cache","live")]
        flags=["--no-opt","--wide-reg-cache","--wide-live-alloc"]
        def build(source):
            nonlocal builds
            src.write_text(source)
            for out,flag in zip(outs,flags):
                out.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,"-o",out,flag],capture_output=True,timeout=120)
                assert q.returncode==0,q.stderr
                builds+=1
            return [x.read_bytes() for x in outs]
        def test(data,want):
            nonlocal checks
            for out in outs:
                assert execute(out,data)==want,(out,data,want)
            checks+=1
        # all locals simultaneously live; spill pressure
        for n in (9,10,16,31):
            build(wide(n))
            for x in (0,1,MASK,1<<63):test(pack(x),(0,pack((x+n*(n-1)//2)&MASK)))
            build(fn(n))
            for x in (0,1,MASK,1<<63):test(pack(x),(0,pack((2*x+3+(n-2)*(n-3)//2)&MASK)))
            build(arr(n))
            for x in (0,1,MASK,1<<63):test(pack(x,4095),(0,pack((x+(n-2)*(n-3)//2)&MASK)))
            test(pack(0,4096),(76,b""))
        # Reuse: values initialized before the next independent output; dead stores cannot clobber.
        source="".join(f"let v{i}={i}\n" for i in range(31))
        source+="".join(f"set v{i}=input64\nwrite64 v{i}\n" for i in range(31))+"exit 0\n"
        bins=build(source);test(pack(*range(31)),(0,pack(*range(31))))
        frames=[struct.unpack_from("<I",x,179)[0] for x in bins]
        assert frames[2]<frames[0],frames
        print("LIVE_FRAME_BYTES",frames,"ELF_BYTES",[len(x) for x in bins],flush=True)
        # Prologue must preserve live parameters even when a later parameter is dead.
        source="fn f(a,b,c,d)\nlet x=a+c\nlet y=x*b\nreturn y\nend\n"
        source+="let x=input64\nlet y=input64\nwrite64 f(x,y,3,99)+x\nexit 0\n"
        build(source)
        for x,y in [(0,0),(MASK,1),(1,MASK),(123,456)]:
            test(pack(x,y),(0,pack(((x+3)*y+x)&MASK)))
        # Backedge, diamond, call, dead-store and syscall paths.
        source="fn f(a,b)\nlet c=a+b\nreturn c*3\nend\n"
        source+="let x=input64\nlet i=0\nlet y=0\n"+"".join(f"let v{k}={k}\n" for k in range(28))
        source+="while i<7\nif i<3\nset y=y+f(x,i)\nelse\nset y=y^f(x,i)\nend\nset v27=y+1\nset i=i+1\nend\nwrite64 y\nwrite64 x\nexit 0\n"
        build(source)
        for x in (0,1,MASK,1<<63):
            y=0
            for i in range(7):
                z=((x+i)*3)&MASK
                y=((y+z) if i<3 else (y^z))&MASK
            test(pack(x),(0,pack(y,x)))
        for _ in range(28):
            source,expected=make_random(rng);build(source)
            for x in [0,1,MASK,*[rng.getrandbits(64) for _ in range(6)]]:
                test(pack(x),(0,expected(x)))
        print("LIVE_ALLOC",builds,"builds",checks,"three-mode differential cases PASS",flush=True)
if __name__=="__main__":main()
