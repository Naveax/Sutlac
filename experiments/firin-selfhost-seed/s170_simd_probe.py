"""S170 test-only exact S169 block replacement probe. Never publish these blocks as runtime emitters.
Runs SSE2 fallback on x86-64 Linux; wide execution requires OS-enabled AVX2 and AVX512F.
All wide prototypes preserve full ZMM0..15 on that host. No runtime STC dispatch claim.
"""
from pathlib import Path
import hashlib, re, subprocess, tempfile, os
ROOT=Path(__file__).resolve().parent
PINS={"w4l4":"3e09ab7a46a16495e82be95877506ff327333c8de3e6366617eafcee8e7fe175",
      "w8l4":"c76e165a9303eea3c721ce997604c2365c6be978b78acee4a9a3ed275fda559b",
      "w8l6":"fd350e1fa0ffdccb20fc0b4d6eaa562ca0bfb9e06ce7efe876e40538b7b1a73c",
      "w8l7":"355a235b683d7f09791b2812df33651da332c98ccbe2008193adb0ac47b505a9"}
def sha(b): return hashlib.sha256(b).hexdigest()
def generate():
    src=(ROOT/"emit_bootstrap_xorprog_sse2wide.stc").read_bytes()
    words=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(words)==1
    base=b"".join(int(line.split()[1]).to_bytes(8,"little") for line in words[0].splitlines())
    assert len(base)==1296 and sha(base)=="512f4316fd1f44a2a5d52add0cce12a5e786276908b6d17b02bd286d5b1d5386"
    Path("base.bin").write_bytes(base)
    Path("prefix.bin").write_bytes(base[:0x3cb])
    for width,lanes in [(4,4),(8,4),(8,6),(8,7)]:
        name=f"w{width}l{lanes}";r="ymm" if width==4 else "zmm";step=2*lanes;regs=step+1;save=regs*64+width*8;stride=lanes*width
        a=[".intel_syntax noprefix",".text","start:",'.incbin "prefix.bin"',"jmp end","vector:",f"sub rsp,{save}"]
        for i in range(regs):a.append(f"vmovdqu64 [rsp+{64*i}],zmm{i}")
        a+=["mov rax,r13"]
        for i in range(width):a += [f"mov [rsp+{regs*64+8*i}],rax","add rax,r14"]
        a += [f"vmovdqu64 {r}0,[rsp+{regs*64}]" if width==8 else f"vmovdqu {r}0,[rsp+{regs*64}]",f"imul rax,r14,{width}","vmovq xmm"+str(step)+",rax",f"vpbroadcastq {r}{step},xmm{step}"]
        for i in range(1,lanes):a += [f"vpaddq {r}{i},{r}{i-1},{r}{step}"]
        a += [f"imul rax,r14,{stride}",f"vmovq xmm{step},rax",f"vpbroadcastq {r}{step},xmm{step}","mov rax,r12","xor edx,edx",f"mov ecx,{stride}","div rcx","mov r12,rax","mov ecx,edx"]
        for i in range(lanes):a.append(f"vpxorq {r}{lanes+i},{r}{lanes+i},{r}{lanes+i}" if width==8 else f"vpxor {r}{lanes+i},{r}{lanes+i},{r}{lanes+i}")
        a+=["loop:"]
        for i in range(lanes):a += [f"vpxorq {r}{lanes+i},{r}{lanes+i},{r}{i}" if width==8 else f"vpxor {r}{lanes+i},{r}{lanes+i},{r}{i}",f"vpaddq {r}{i},{r}{i},{r}{step}"]
        a+=["dec r12","jnz loop"]
        for i in range(1,lanes):a.append(f"vpxorq {r}{lanes},{r}{lanes},{r}{lanes+i}" if width==8 else f"vpxor {r}{lanes},{r}{lanes},{r}{lanes+i}")
        a += ["vmovq r13,xmm0",f"vmovdqu64 [rsp+{regs*64}],{r}{lanes}" if width==8 else f"vmovdqu [rsp+{regs*64}],{r}{lanes}","xor ebx,ebx"]
        for i in range(width):a.append(f"xor rbx,[rsp+{regs*64+8*i}]")
        for i in range(regs):a.append(f"vmovdqu64 zmm{i},[rsp+{64*i}]")
        a += [f"add rsp,{save}","test ecx,ecx","jz restore","tail:","xor rbx,r13","add r13,r14","dec ecx","jnz tail","restore:",".byte 0xe9",".long 0x3aa - (. + 4 - start)","end:","nop",".balign 8,0x90"]
        Path(name+".S").write_text("\n".join(a)+"\n")
        subprocess.run(["gcc","-c",name+".S","-o",name+".o"],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",name+".o",name+".bin"],check=True)
        data=Path(name+".bin").read_bytes()
        assert data[:0x3cb]==base[:0x3cb] and data[0x3cb]==0xe9 and data[0x3d0:0x3d3]==bytes.fromhex("4881ec")
        assert sha(data)==PINS[name],(name,sha(data))
        print("S170_PROBE_PIN",name,len(data),sha(data),flush=True)
    a=[".text"]
    for name in ["base",*PINS]:
        a+=[".global "+name,name+":","push %rdi","push %rsi","push %rdx",f'.incbin "{name}.bin"',"pop %rax","ret"]
    a+=['.section .note.GNU-stack,"",@progbits']
    Path("wrapwide.S").write_text("\n".join(a)+"\n")
def abi():
    a=[".intel_syntax noprefix",".text"]
    for name in PINS:
        a+=[".global abi_"+name,"abi_"+name+":","push rbp","push rbx","push r12","push r13","push r14","push r15","sub rsp,16","mov rbp,rsp","mov qword ptr [rsp],0x12345678","mov qword ptr [rsp+8],0x76543210","push rdi","push rsi","push rdx"]
        for i,r in enumerate(["rbx"]+[f"r{k}" for k in range(8,16)]):a.append(f"mov {r},{1192960+i*257}")
        for i in range(16):a.append(f"vmovdqu64 zmm{i},[rip+sentinel{i}]")
        a += [f'.incbin "{name}.bin"',"pop rax","cmp rsp,rbp",f"jne fail_{name}","cmp qword ptr [rsp],0x12345678",f"jne fail_{name}","cmp qword ptr [rsp+8],0x76543210",f"jne fail_{name}"]
        for i,r in enumerate(["rbx"]+[f"r{k}" for k in range(8,16)]):a += [f"cmp {r},{1192960+i*257}",f"jne fail_{name}"]
        for i in range(16):a += [f"vpcmpeqq k1,zmm{i},[rip+sentinel{i}]","kmovw eax,k1","cmp eax,255",f"jne fail_{name}"]
        a += ["mov eax,1",f"jmp done_{name}",f"fail_{name}:","xor eax,eax",f"done_{name}:","mov rsp,rbp","add rsp,16","pop r15","pop r14","pop r13","pop r12","pop rbx","pop rbp","ret"]
    a+=[".section .rodata",".balign 64"]
    for i in range(16):a += [f"sentinel{i}:",".byte "+",".join(str((i*13+j*37+19)%256) for j in range(64))]
    a+=['.section .note.GNU-stack,"",@progbits']
    Path("abiwide.S").write_text("\n".join(a)+"\n")
def main():
    old=Path.cwd()
    with tempfile.TemporaryDirectory(prefix="s170-probe-") as d:
        try:
            os.chdir(d)
            generate()
            abi()
            os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
            cc=os.environ.get("CC","gcc")
            assert cc in ("gcc","clang")
            flags=[cc,"-O3","-march=x86-64","-Wall","-Wextra","-Werror"]
            subprocess.run(flags+["-std=c17",str(ROOT/"s170_isa_gate_test.c"),str(ROOT/"s170_isa_gate.S"),"-o","gate"],check=True)
            subprocess.run(["./gate"],check=True,timeout=30)
            subprocess.run(flags+[str(ROOT/"s170_simd_probe.c"),str(ROOT/"s170_isa_gate.S"),"wrapwide.S","abiwide.S","-o","probe"],check=True)
            subprocess.run(["./probe","--baseline-only"],check=True,timeout=120)
            subprocess.run(["./probe"],check=True,timeout=120)
        finally: os.chdir(old)
if __name__=="__main__":main()
