"""Native wide-cache differential, exact symbol search, and actual ELF execution."""
import pathlib
import random
import struct
import subprocess
import tempfile
import sys
import time
import statistics
import json

ROOT = pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/"firin-bootstrap-b01"))
from test_stack_locals import wide, fn, arr
MASK=(1<<64)-1
def pack(*x):return struct.pack("<"+"Q"*len(x),*x)
def run(exe,data=b""):
    p=subprocess.run([exe],input=data,capture_output=True,timeout=10)
    assert not p.stderr,p.stderr
    return p.returncode,p.stdout
def build(cc,src,out,flags):
    out.unlink(missing_ok=True)
    p=subprocess.run([cc,src,"-o",out,*flags],capture_output=True,timeout=120)
    assert p.returncode==0 and out.exists(),p.stderr
    return out.read_bytes()
def main():
    default,large=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0xB016D)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);src=t/"input.stc";a=t/"a";b=t/"b";checks=0;builds=0
        for n in (3,9,10,16,31):
            for source,oracle,has_array in [
                    (wide(n),lambda x:(x+n*(n-1)//2)&MASK,False),
                    (fn(n),lambda x:(2*x+3+(n-2)*(n-3)//2)&MASK,False),
                    (arr(n),lambda x:(x+(n-2)*(n-3)//2)&MASK,True)]:
                src.write_text(source)
                build(large,src,a,["--no-opt"]);build(large,src,b,["--wide-reg-cache"]);builds+=2
                for x in [0,1,255,1<<63,MASK,*[rng.getrandbits(64) for _ in range(6)]]:
                    data=pack(x,4095) if has_array else pack(x)
                    expected=(0,pack(oracle(x)))
                    assert run(a,data)==run(b,data)==expected
                    checks+=1
                if has_array:
                    assert run(a,pack(1,4096))==run(b,pack(1,4096))==(76,b"")
                    checks+=1
        # Nested calls with values live across callee, syscall and modulo.
        src.write_text("fn f(a,b)\nlet c=a+b\nlet d=a*b\nreturn c+d\nend\n"
                       "fn g(a,b)\nlet c=a+1\nlet d=b+2\nlet z=f(c,d)\nreturn c+d+z\nend\n"
                       "let x=input64\nlet i=0\nlet y=input64\n"+
                       "".join(f"let v{k}={k}\n" for k in range(28))+
                       "while i<3\nset v27=v27+g(x,i)\nset i=i+1\nend\n"
                       "write64 v27\nwrite64 v27%y\nwrite64 x\nexit 0\n")
        scalar=build(large,src,a,["--no-opt"]);cached=build(large,src,b,["--wide-reg-cache"]);builds+=2
        for x in [0,1,255,1<<63,MASK,*[rng.getrandbits(64) for _ in range(20)]]:
            v=(27+sum((2*((x+1)+(i+2))+(x+1)*(i+2)) for i in range(3)))&MASK
            for y in [1,17,MASK]:
                assert run(a,pack(x,y))==run(b,pack(x,y))==(0,pack(v,v%y,x));checks+=1
            assert run(a,pack(x,0))==run(b,pack(x,0))==(75,pack(v));checks+=1
        assert run(a,pack(1))==run(b,pack(1))==(74,b"");checks+=1
        # Measure repeated full process with symmetric randomized order.
        samples={"scalar":[],"cached":[]}
        for _ in range(41):
            order=[("scalar",a),("cached",b)];rng.shuffle(order)
            for label,exe in order:
                start=time.perf_counter_ns();got=run(exe,pack(123,17))
                samples[label].append(time.perf_counter_ns()-start)
                assert got==run(a,pack(123,17))
        print("WIDE_CACHE",builds,"builds",checks,"differential cases PASS",flush=True)
        print("WIDE_CACHE_DIAGNOSTIC",json.dumps({"bytes":{"scalar":len(scalar),"cached":len(cached)},"raw_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}}),flush=True)
        src.write_text(wide(9))
        for cc,flags in [(default,["--wide-reg-cache"]),(large,[]),(large,["--no-opt","--wide-reg-cache"])]:
            a.unlink(missing_ok=True)
            p=subprocess.run([cc,src,"-o",a,*flags],capture_output=True,timeout=120)
            assert p.returncode==1 and not a.exists()
        print("WIDE_CACHE_POLICY 3 PASS",flush=True)
        for mode,flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            build(default,ROOT/"symbol_lookup.stc",a,flags)
            build(default,ROOT/"emit_binary_exit.stc",b,flags)
            sym=0;elf=0
            def symbol_input(key,names):
                return pack(len(names),len(key),*key,*(x for name in names for x in (len(name),*name)))
            vectors=[(b"abcdX",[b"abcdY",b"abcdX"]),(b"x",[]),(b"x",[b"x",b"x"]),(bytes(64),[bytes(64)]),(b"z",[b"x"]*4096)]
            for _ in range(160):
                key=rng.randbytes(rng.randrange(1,65))
                names=[rng.randbytes(rng.randrange(1,65)) for _ in range(rng.randrange(0,25))]
                if rng.randrange(2):names.insert(rng.randrange(len(names)+1),key)
                vectors.append((key,names))
            for key,names in vectors:
                match=[i for i,v in enumerate(names) if v==key]
                expected=(65,b"") if len(match)>1 else (0,pack(match[0] if match else MASK))
                assert run(a,symbol_input(key,names))==expected;sym+=1
            for data,status in [(pack(4097,1),65),(pack(1,0),65),(pack(1,65),65),(pack(1,1,256),65),(pack(1,1,65,0),65),(pack(1,1,65,1,256),65),(pack(1,1),74)]:
                assert run(a,data)==(status,b"");sym+=1
            out=t/"emitted"
            for op in range(1,5):
                for x,y in [(0,0),(MASK,1),(1,MASK),(MASK,MASK),(1<<63,2),*[ (rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64)]]:
                    status,data=run(b,pack(op,x,y))
                    assert status==0 and len(data)==224
                    assert data[:4]==b"\x7fELF" and struct.unpack_from("<Q",data,24)[0]==0x4000b0
                    assert struct.unpack_from("<QQ",data,96)==(224,224)
                    assert struct.unpack_from("<II",data,120)==(0x6474e551,6)
                    assert struct.unpack_from("<Q",data,184)[0]==x and struct.unpack_from("<Q",data,200)[0]==y
                    assert data[208:211]==[b"\x48\x01\xc8",b"\x48\x29\xc8",b"\x48\x31\xc8",b"\x48\x0f\xaf"][op-1]
                    out.write_bytes(data);out.chmod(0o700)
                    want=[x+y,x-y,x^y,x*y][op-1]&255
                    assert run(out)==(want,b"")
                    assert run(b,pack(op,x,y))==(0,data)
                    elf+=1
            for data,status in [(pack(0,1,2),65),(pack(5,1,2),65),(pack(MASK,1,2),65),(pack(1,2),74)]:
                assert run(b,data)==(status,b"");elf+=1
            print("SELFHOST_MORE",mode,"symbol",sym,"elf",elf,"PASS",flush=True)
    print("FULL_SELFHOST NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()
