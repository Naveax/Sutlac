"""Actual private ABI tests for 4..16 arguments, all wide modes."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile

MASK=(1<<64)-1
def pack(*x):return struct.pack("<"+"Q"*len(x),*x)
def run(exe,data):
    p=subprocess.run([exe],input=data,capture_output=True,timeout=10)
    assert not p.stderr,p.stderr
    return p.returncode,p.stdout
def weighted(vals):
    return sum((i+1)*v for i,v in enumerate(vals))&MASK
def main():
    default,wide,extended=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0xA1601)
    builds=cases=rejects=0
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);src=t/"in.stc";out=t/"out"
        def build(cc,source,flags,err=None):
            nonlocal builds,rejects
            src.write_text(source);out.unlink(missing_ok=True)
            p=subprocess.run([cc,src,"-o",out,*flags],capture_output=True,timeout=120)
            if err:
                assert p.returncode==1 and err in p.stderr and not out.exists(),p.stderr
                rejects+=1;return
            assert p.returncode==0 and out.exists(),p.stderr
            builds+=1
            return out.read_bytes()
        modes=[["--no-opt"],["--wide-reg-cache"],["--wide-live-alloc"]]
        for n in (1,4,5,8,12,16):
            names=[f"a{i}" for i in range(n)]
            decl="fn f("+",".join(names)+")\nreturn "+"+".join(f"{i+1}*{v}" for i,v in enumerate(names))+"\nend\n"
            args=",".join("input64" for _ in names)
            # A live left expression plus a call with arguments spilled past five registers.
            source=decl+"array a[4096]\nlet x=input64\nset a[4095]=x\nwrite64 a[4095]+f("+args+")\nwrite64 a[4095]\nexit 0\n"
            if n<=4:
                for mode in modes:
                    old=build(wide,source,mode)
                    new=build(extended,source,mode)
                    for x in (0,1,MASK,1<<63):
                        vals=[rng.getrandbits(64) for _ in names]
                        expected=(0,pack((x+weighted(vals))&MASK,x))
                        for binary in (old,new):
                            out.write_bytes(binary);out.chmod(0o700)
                            assert run(out,pack(x,*vals))==expected
                        cases+=1
            for mode in modes:
                build(extended,source,mode)
                for x in [0,1,MASK,1<<63,*[rng.getrandbits(64) for _ in range(12)]]:
                    vals=[rng.getrandbits(64) for _ in names]
                    assert run(out,pack(x,*vals))==(0,pack((x+weighted(vals))&MASK,x))
                    cases+=1
                assert run(out,pack(0,*([1]*(n-1))))==(74,b"")
                cases+=1
        # Nested calls preserve earlier scratch/spill arguments and live parameters.
        names=[f"a{i}" for i in range(16)]
        sig=",".join(names)
        source="fn f("+sig+")\nreturn "+"+".join(f"{i+1}*{v}" for i,v in enumerate(names))+"\nend\n"
        source+="fn g("+sig+")\nlet z=f("+",".join(reversed(names))+")\nreturn z+a0+a15\nend\n"
        args=["input64"]*16
        args[9]="f("+",".join(["input64"]*16)+")"
        source+="let x=input64\nwrite64 x+g("+",".join(args)+")\nwrite64 x\nexit 0\n"
        for mode in modes:
            build(extended,source,mode)
            for _ in range(32):
                x=rng.getrandbits(64)
                left=[rng.getrandbits(64) for _ in range(9)]
                inner=[rng.getrandbits(64) for _ in range(16)]
                right=[rng.getrandbits(64) for _ in range(6)]
                vals=left+[weighted(inner)]+right
                want=(x+weighted(list(reversed(vals)))+vals[0]+vals[-1])&MASK
                assert run(out,pack(x,*left,*inner,*right))==(0,pack(want,x))
                cases+=1
        # Type validation and narrow return values across the new outgoing region.
        sig=",".join(f"a{i}:u8" for i in range(16))
        source="fn narrow("+sig+")->u8\nreturn "+"+".join(f"a{i}" for i in range(16))+"\nend\n"
        source+="write64 u64(narrow("+",".join("u8(input64)" for _ in range(16))+"))\nexit 0\n"
        for mode in modes:
            build(extended,source,mode)
            for _ in range(16):
                vals=[rng.getrandbits(64) for _ in range(16)]
                assert run(out,pack(*vals))==(0,pack(sum(vals)&255))
                cases+=1
        def source_n(n):
            return "fn f("+",".join(f"a{i}" for i in range(n))+")\nreturn a0\nend\nexit 0\n"
        build(default,source_n(5),[],b"invalid parameter")
        build(wide,source_n(5),["--no-opt"],b"invalid parameter")
        build(extended,source_n(17),["--no-opt"],b"invalid parameter")
        build(extended,"fn f(a,b,c,d,e)\nreturn a\nend\nwrite64 f(1,2,3,4)\nexit 0\n",["--no-opt"],b"wrong argument count")
        build(extended,source_n(5),[],b"wide locals require")
        print("ARGUMENT_ABI",builds,"builds",cases,"cases",rejects,"rejects PASS",flush=True)
if __name__=="__main__":main()
