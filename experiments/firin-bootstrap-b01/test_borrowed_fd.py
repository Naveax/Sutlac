"""Real inherited regular file descriptors, offsets, exact-width errors."""
import os
import pathlib
import random
import struct
import subprocess
import sys
import tempfile

MASK=(1<<64)-1
def pack(*x):return struct.pack("<"+"Q"*len(x),*x)
def main():
    default,wide,fdcc=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0xFD0501)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);src=t/"in.stc";exe=t/"out"
        def build(cc,source,flags,err=None):
            src.write_text(source);exe.unlink(missing_ok=True)
            p=subprocess.run([cc,src,"-o",exe,*flags],capture_output=True,timeout=120)
            if err:
                assert p.returncode==1 and err in p.stderr and not exe.exists(),p.stderr
            else:assert p.returncode==0 and exe.exists(),p.stderr
        def run(fds=(),data=b""):
            p=subprocess.run([exe],input=data,pass_fds=fds,capture_output=True,timeout=5)
            assert not p.stderr,p.stderr
            return p.returncode,p.stdout
        cases=rejects=0
        modes=[["--no-opt"],["--wide-reg-cache"],["--wide-live-alloc"]]
        for mode in modes:
            with (t/"source.bin").open("w+b",buffering=0) as fi,(t/"target.bin").open("w+b",buffering=0) as fo:
                a,b=fi.fileno(),fo.fileno()
                assert 3<=a<=1023 and 3<=b<=1023
                source=f"let x=input64\nlet y=read64fd({a})\nwrite64fd {b}, x+y+read64fd({a})\nwrite64 y\nexit 0\n"
                build(fdcc,source,mode)
                for _ in range(40):
                    x,y,z=[rng.getrandbits(64) for _ in range(3)]
                    fi.seek(0);fi.truncate(0);fi.write(pack(77,y,z,88));fi.seek(8)
                    fo.seek(0);fo.truncate(0);fo.write(pack(99,0,66));fo.seek(8)
                    assert run((a,b),pack(x))==(0,pack(y))
                    assert fi.tell()==24 and fo.tell()==16
                    fo.seek(0);assert fo.read()==pack(99,(x+y+z)&MASK,66)
                    cases+=1
                fi.seek(0);fi.truncate(0);fi.write(pack(1)+b"short");fi.seek(0)
                fo.seek(0);fo.truncate(0)
                fi.seek(0);assert run((a,b),pack(2))==(74,b"")
                assert fo.tell()==0 and (t/"target.bin").stat().st_size==0
                cases+=1
                build(fdcc,f"write64 read64fd({a})\nexit 0\n",mode)
                assert run()==(74,b"");cases+=1
                build(fdcc,f"write64fd {b}, 123\nexit 0\n",mode)
                assert run()==(74,b"");cases+=1
            with (t/"source.bin").open("rb",buffering=0) as ro:
                build(fdcc,f"write64fd {ro.fileno()}, 123\nexit 0\n",mode)
                assert run((ro.fileno(),))==(74,b"");cases+=1
            with (t/"target.bin").open("wb",buffering=0) as wo:
                build(fdcc,f"write64 read64fd({wo.fileno()})\nexit 0\n",mode)
                assert run((wo.fileno(),))==(74,b"");cases+=1
            # Standard input/output remains identical in the experimental build.
            build(fdcc,"write64 input64+input64\nexit 0\n",mode)
            assert run(data=pack(MASK,1))==(0,pack(0));cases+=1
        for source,err in [
            ("write64 read64fd(2)\nexit 0\n",b"descriptor outside"),
            ("write64 read64fd(1024)\nexit 0\n",b"descriptor outside"),
            ("write64 read64fd(18446744073709551616)\nexit 0\n",b"descriptor outside"),
            ("write64 read64fd(input64)\nexit 0\n",b"expected literal descriptor"),
            ("write64fd 0, 1\nexit 0\n",b"descriptor outside"),
            ("write64fd 3 1\nexit 0\n",b"expected comma"),
            ("fn f()\nreturn read64fd(3)\nend\nexit 0\n",b"descriptor I/O not permitted"),
            ("fn f()\nwrite64fd 3, 1\nreturn 0\nend\nexit 0\n",b"descriptor I/O not permitted")]:
            build(fdcc,source,["--no-opt"],err);rejects+=1
        build(default,"write64 read64fd(3)\nexit 0\n",[],b"unknown function");rejects+=1
        build(wide,"write64 read64fd(3)\nexit 0\n",["--no-opt"],b"unknown function");rejects+=1
        # Preserve old unreserved identifier in the disabled build.
        build(default,"let read64fd=7\nwrite64 read64fd\nexit 0\n",[])
        assert run()==(0,pack(7));cases+=1
        print("BORROWED_FD",cases,"native cases",rejects,"rejects PASS",flush=True)
if __name__=="__main__":main()
