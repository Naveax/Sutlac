"""S176 test-only AVX-512 geometry and syscall failure-path probe.
Requires Linux x86-64, GNU assembler and an isolated, immutable CPU affinity.
Do not use warm wrapper timings as frozen competitor results.
"""
from pathlib import Path
import hashlib, os, re, struct, subprocess, tempfile
from s170_simd_probe import generate as generate_s170
from s172_cache_probe import abi
ROOT=Path(__file__).resolve().parent
PINS={
    "s175":(2088,"dcf93966733b1fa78c6fc3381a45b07d58620dc8c7b5585aa03e2f644ac027be"),
    "shift":(2080,"d910cb2ee8ceb65ad0c2e39e68f9f171fa643ba2248e2d998619ad09dbeb63d4"),
    "reduce":(2048,"66c41b215aa36361990c62411fe9668d46debb4e96cc2e9ef9d1e8518fe547e1"),
    "both":(2040,"5c73cccf6b9392f243557128505709475a34c4663a1371c4d34b61444cd76dd2"),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate():
    generate_s170()
    src=(ROOT/"emit_bootstrap_xorprog_affinity.stc").read_bytes()
    matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(matches)==1
    base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in matches[0].splitlines())
    assert (len(base),sha(base))==PINS["s175"]
    Path("s175.bin").write_bytes(base)
    Path("prefix.bin").write_bytes(base[:0x625])
    wide=Path("w8l4.S").read_text().split("vector:\n",1)[1].split("restore:\n",1)[0]
    oldq="mov rax,r12\nxor edx,edx\nmov ecx,32\ndiv rcx\nmov r12,rax\nmov ecx,edx"
    newq="mov ecx,r12d\nand ecx,31\nshr r12,5"
    oldr="vmovdqu64 [rsp+576],zmm4\nxor ebx,ebx\n"+"\n".join(f"xor rbx,[rsp+{i}]" for i in range(576,640,8))
    newr="vextracti64x4 ymm5,zmm4,1\nvpxor ymm4,ymm4,ymm5\nvextracti128 xmm5,ymm4,1\nvpxor xmm4,xmm4,xmm5\nvpsrldq xmm5,xmm4,8\nvpxor xmm4,xmm4,xmm5\nvmovq rbx,xmm4"
    for name,q,r in [("s175",False,False),("shift",True,False),("reduce",False,True),("both",True,True)]:
        s=wide
        for old,new,flag in [(oldq,newq,q),(oldr,newr,r)]:
            assert s.count(old)==1
            if flag:s=s.replace(old,new)
        s='.intel_syntax noprefix\n.text\nstart:\n.incbin "prefix.bin"\nvector:\n'+s+'restore:\n.byte 0xe9\n.long 0x3aa - (. + 4 - start)\n.balign 8,0x90\n'
        Path("repro.S").write_text(s)
        subprocess.run(["gcc","-c","repro.S","-o","repro.o"],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text","repro.o","repro.raw"],check=True)
        a=bytearray(Path("repro.raw").read_bytes())
        assert a[:0x625]==base[:0x625]
        for off in (0xa0,0x3bf,0x3cb):
            assert a[off]==0xe9
            struct.pack_into("<i",a,off+1,len(a)-off-5)
        assert (len(a),sha(a))==PINS[name]
        if name=="s175":assert a==base
        Path(name+".bin").write_bytes(a)
        print("S176_PIN",name,len(a),sha(a),flush=True)
    # The fallback comparison wrapper consumes the exact historical S171 base.
    src=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
    m=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(m)==1
    b=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in m[0].splitlines())
    assert len(b)==1296 and sha(b)=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
    Path("base.bin").write_bytes(b)
def main():
    cc=os.environ.get("CC","gcc");assert cc in ("gcc","clang")
    cwd=Path.cwd();affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix="s176-vector-") as d:
        try:
            os.chdir(d);generate();abi()
            os.sched_setaffinity(0,{min(affinity)})
            flags=[cc,"-O3","-Wall","-Wextra","-Werror","-march=x86-64"]
            gate=ROOT/"s170_isa_gate.S"
            subprocess.run(flags+[ROOT/"s176_compare.c",ROOT/"s176_compare.S",gate,"-o","compare"],check=True)
            subprocess.run(["./compare"],check=True,timeout=120)
            for name in ("shift","reduce","both"):
                Path("candidate.bin").write_bytes(Path(name+".bin").read_bytes())
                subprocess.run(flags+[ROOT/"s173_work_abi.c","abi.S",gate,"-o","abi"],check=True)
                print("S176_ABI",name,flush=True)
                p=subprocess.run(["./abi"],timeout=120)
                if p.returncode==77:print("S176_ABI_SKIP",name,flush=True)
                else:p.check_returncode()
            Path("candidate.bin").write_bytes(Path("s175.bin").read_bytes())
            subprocess.run(flags+[ROOT/"s176_failclosed.c",ROOT/"s172_cache_wrap.S","-o","failclosed"],check=True)
            subprocess.run(["./failclosed"],check=True,timeout=120)
        finally:
            os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
