"""S172 test-only lazy feature cache in an explicitly owned 544-byte stack frame.
No runtime emitter integration. Single CPU affinity must remain unchanged.
Compare cold CPUID cost separately from amortized warm batch; never use as frozen scores.
"""
from pathlib import Path
import os, re, struct, hashlib, subprocess, tempfile
from s170_simd_probe import generate as generate_s170
ROOT=Path(__file__).resolve().parent
def generate():
    generate_s170()
    wide=Path("w8l4.S").read_text().split("vector:\n",1)[1].split("restore:\n",1)[0]
    src=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
    matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(matches)==1
    base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in matches[0].splitlines())
    assert len(base)==1296 and hashlib.sha256(base).hexdigest()=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
    Path("base.bin").write_bytes(base)
    Path("prefix.bin").write_bytes(base)
    s='''.intel_syntax noprefix
.text
start:
.incbin "prefix.bin"
.global gate
gate:
 cmp r12,1024
 jb fallback
 mov eax,dword ptr [rbp-536]
 cmp eax,2
 je vector
 test eax,eax
 jnz fallback
 xor eax,eax
 xor ecx,ecx
 cpuid
 cmp eax,7
 jb deny
 mov eax,1
 xor ecx,ecx
 cpuid
 and ecx,0x1c000000
 cmp ecx,0x1c000000
 jne deny
 xor ecx,ecx
 xgetbv
 and eax,0xe6
 cmp eax,0xe6
 jne deny
 mov eax,7
 xor ecx,ecx
 cpuid
 and ebx,0x10020
 cmp ebx,0x10020
 jne deny
 mov dword ptr [rbp-536],2
 jmp vector
deny:
 mov dword ptr [rbp-536],1
fallback:
 .byte 0xe9
 .long 0x3d0 - (. + 4 - start)
vector:
'''+wide+'''restore:
.byte 0xe9
.long 0x3aa - (. + 4 - start)
.global finish
finish:
.balign 8,0x90
'''
    Path("candidate.S").write_text(s)
    subprocess.run(["gcc","-c","candidate.S","-o","candidate.o"],check=True)
    subprocess.run(["objcopy","-O","binary","-j",".text","candidate.o","candidate.raw"],check=True)
    syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(["nm","candidate.o"],text=True).splitlines() if len(l.split())==3}
    a=bytearray(Path("candidate.raw").read_bytes())
    assert a[:len(base)]==base
    end=len(a); gate=syms["gate"]; assert gate==len(base)
    for off,target in [(0xa0,end),(0x3bf,end),(0x3cb,end),(0x110,gate)]:
        assert a[off]==0xe9
        struct.pack_into("<i",a,off+1,target-off-5)
    assert len(a)==1936 and hashlib.sha256(a).hexdigest()=="2f688a581eee37d1d3c80788fc31dc8e10069139ab3662f091b5ef4a365af691"
    Path("candidate.bin").write_bytes(a)
    print("S172_PIN 1936 2f688a581eee37d1d3c80788fc31dc8e10069139ab3662f091b5ef4a365af691",flush=True)
def abi():
    s=['.intel_syntax noprefix','.text','.global check172','check172:','push rbp','mov rbp,rsp','sub rsp,544','mov dword ptr [rbp-536],ecx','mov qword ptr [rbp-528],0x12345678','mov qword ptr [rbp-520],0x76543210','push rbx','push r12','push r13','push r14','push r15','push rdi','push rsi','push rdx']
    regs=['rbx']+[f'r{i}' for i in range(8,16)]
    for i,r in enumerate(regs):s.append(f'mov {r},{1192960+i*257}')
    for i in range(32):s.append(f'vmovdqu64 zmm{i},[rip+sentinel{i}]')
    s+=['.incbin "candidate.bin"','pop rax','lea rax,[rbp-584]','cmp rsp,rax','jne fail','cmp qword ptr [rbp-528],0x12345678','jne fail','cmp qword ptr [rbp-520],0x76543210','jne fail']
    for i,r in enumerate(regs):s += [f'cmp {r},{1192960+i*257}','jne fail']
    for i in range(32):s += [f'vpcmpeqq k1,zmm{i},[rip+sentinel{i}]','kmovw eax,k1','cmp eax,255','jne fail']
    s+=['mov eax,1','jmp done','fail:','xor eax,eax','done:','lea rsp,[rbp-584]','pop r15','pop r14','pop r13','pop r12','pop rbx','leave','ret','.section .rodata','.balign 64']
    for i in range(32):s += [f'sentinel{i}:','.byte '+','.join(str((i*13+j*37+19)%256) for j in range(64))]
    s+=['.section .note.GNU-stack,"",@progbits']
    Path("abi.S").write_text("\n".join(s)+"\n")
def main():
    cc=os.environ.get("CC","gcc"); assert cc in ("gcc","clang")
    cwd=Path.cwd(); affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix="s172-cache-") as d:
        try:
            os.chdir(d); generate(); abi()
            os.sched_setaffinity(0,{min(affinity)})
            flags=[cc,"-O3","-Wall","-Wextra","-Werror","-march=x86-64"]
            gate=ROOT/"s170_isa_gate.S"
            subprocess.run(flags+[ROOT/"s172_cache_probe.c",ROOT/"s172_cache_wrap.S",gate,"-o","probe"],check=True)
            subprocess.run(["./probe"],check=True,timeout=120)
            subprocess.run(flags+[ROOT/"s172_cache_abi.c","abi.S",gate,"-o","abi"],check=True)
            p=subprocess.run(["./abi"],timeout=120)
            if p.returncode==77: print("S172_ABI_WIDE SKIP",flush=True)
            else: p.check_returncode()
        finally:
            os.chdir(cwd); os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
