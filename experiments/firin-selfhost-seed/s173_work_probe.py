"""S173 test-only work-budget ISA dispatch; not an STC runtime emitter.
A pinned single CPU and caller-owned frame are mandatory. No general hotplug claim.
"""
from pathlib import Path
import hashlib, os, struct, subprocess, tempfile
from s172_cache_probe import generate as generate_s172, abi
ROOT=Path(__file__).resolve().parent
PIN="664429179b7931570073764ccfe3d90c2bef9a2fed8ce788e95dde4530ddba89"
def generate():
    generate_s172()
    s=Path("candidate.S").read_text()
    old=" cmp eax,2\n je vector\n test eax,eax\n jnz fallback"
    new=" cmp eax,0x80000002\n je vector\n cmp eax,0x80000001\n je fallback\n cmp eax,0x100000\n jae fallback\n add eax,r12d\n cmp eax,0x100000\n jae detect\n mov dword ptr [rbp-536],eax\n jmp fallback\n detect:"
    for before,after in [(old,new),("mov dword ptr [rbp-536],2","mov dword ptr [rbp-536],0x80000002"),("mov dword ptr [rbp-536],1","mov dword ptr [rbp-536],0x80000001")]:
        assert s.count(before)==1
        s=s.replace(before,after)
    Path("candidate.S").write_text(s)
    subprocess.run(["gcc","-c","candidate.S","-o","candidate.o"],check=True)
    subprocess.run(["objcopy","-O","binary","-j",".text","candidate.o","candidate.raw"],check=True)
    a=bytearray(Path("candidate.raw").read_bytes());base=Path("base.bin").read_bytes()
    assert a[:len(base)]==base
    for off,target in [(0xa0,len(a)),(0x3bf,len(a)),(0x3cb,len(a)),(0x110,len(base))]:
        assert a[off]==0xe9
        struct.pack_into("<i",a,off+1,target-off-5)
    assert len(a)==1976 and hashlib.sha256(a).hexdigest()==PIN
    Path("candidate.bin").write_bytes(a)
    print("S173_PIN",len(a),PIN,flush=True)
def main():
    cc=os.environ.get("CC","gcc"); assert cc in ("gcc","clang")
    cwd=Path.cwd(); affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix="s173-work-") as d:
        try:
            os.chdir(d); generate(); abi()
            os.sched_setaffinity(0,{min(affinity)})
            flags=[cc,"-O3","-Wall","-Wextra","-Werror","-march=x86-64"]
            gate=ROOT/"s170_isa_gate.S"
            subprocess.run(flags+[ROOT/"s173_work_probe.c",ROOT/"s172_cache_wrap.S",gate,"-o","probe"],check=True)
            subprocess.run(["./probe"],check=True,timeout=120)
            subprocess.run(flags+[ROOT/"s173_work_abi.c","abi.S",gate,"-o","abi"],check=True)
            p=subprocess.run(["./abi"],timeout=120)
            if p.returncode==77: print("S173_ABI_WIDE SKIP",flush=True)
            else: p.check_returncode()
        finally:
            os.chdir(cwd); os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
