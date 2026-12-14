"""S181/S182 native experimental byte patches; exact S171 control, no default change."""
from pathlib import Path
import subprocess,hashlib,struct,os,tempfile,sys
from s178_sse2_probe import generate as base_generate
ROOT=Path(__file__).resolve().parent
PIN="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
PINS={
"odd":(1352,"fd7b6f05ead64a0c75a8d98a81e9019794635f39eceacda2ee9c87dddc336c9a"),
"period":(1368,"dd045ff28906a7276990c7c971b2714ef645f6cba8ee89a1568510293797f749"),
"bounded":(1384,"d4c0d1abfd316cf41945e9b56034fdba5ff3ebcba69dc8d432f2043314d8e2bb"),
"zero":(1296,"c0c1f04927877a3cf1542875d179e3087806e30522ae30784f26de3361fb918f"),
"mask":(1296,"00c09731e789123f253956874cb8608b2862fa095c2027f2901116bbdfb2c0d0"),
"both":(1296,"0fb759092579f22becbd3ba33f67879e041e2e92ea004bc0ab1cc36f09feeee0"),
}
def assemble(name,s):
    Path(name+".S").write_text(s)
    subprocess.run(["gcc","-c",name+".S","-o",name+".o"],check=True)
    subprocess.run(["objcopy","-O","binary","-j",".text",name+".o",name+".raw"],check=True)
    return bytearray(Path(name+".raw").read_bytes())
def jmp(b,off,target):
    assert b[off]==0xe9
    struct.pack_into("<i",b,off+1,target-off-5)
def generate(mode):
    base_generate()
    base=Path("base.bin").read_bytes();assert len(base)==1296 and hashlib.sha256(base).hexdigest()==PIN
    original=Path("wrap.S").read_text()
    if mode=="period":
        variants={
"odd":"""test r12,r12
jns floor
test r14b,1
jz floor
mov rax,r12
neg rax
cmp rax,r12
jae floor
mov rdi,r12
imul rdi,r14
add r13,rdi
mov r12,rax
jmp dispatch""",
"period":"""mov r8,r12
bsf rcx,r14
mov rax,-1
shr rax,cl
and r12,rax
jz zero
lea rdi,[rax+1]
sub rdi,r12
cmp rdi,r12
jae reduced
mov rax,r12
imul rax,r14
add r13,rax
mov r12,rdi
reduced:
cmp r12,r8
je floor
jmp dispatch""",
"bounded":"""cmp r12,0x40000000
jb floor
mov r8,r12
bsf rcx,r14
mov rax,-1
shr rax,cl
mov rdi,r12
and rdi,rax
jz zero
lea rsi,[rax+1]
sub rsi,rdi
cmp rsi,rdi
jae reduced
mov rax,rdi
imul rax,r14
add r13,rax
mov rdi,rsi
reduced:
cmp rdi,r8
je floor
mov r12,rdi
jmp dispatch""",
}
        for name,code in variants.items():
            s='.intel_syntax noprefix\n.text\nstart:\n.incbin "base.bin"\n'+code+'\nfloor:\n.byte 0xe9\n.long 0x1b1-(.-start+4)\nzero:\n.byte 0xe9\n.long 0x3aa-(.-start+4)\ndispatch:\n.byte 0xe9\n.long 0xca-(.-start+4)\n.balign 8,0x90\n'
            b=assemble(name,s);assert b[:1296]==base
            for off in (0xa0,0x3bf,0x3cb):jmp(b,off,len(b))
            if name=="bounded":
                assert b[0xda:0xdc]==bytes.fromhex("7739") and b[0x11a:0x11f]==b"\x90"*5
                b[0xdb]=0x11a-0xdc;b[0x11a]=0xe9;jmp(b,0x11a,1296)
            else:jmp(b,0x115,1296)
            assert (len(b),hashlib.sha256(b).hexdigest())==PINS[name]
            Path(name+".bin").write_bytes(b);print("S181_PIN",name,len(b),hashlib.sha256(b).hexdigest(),flush=True)
    elif mode=="closed":
        variants=("zero","mask","both")
        p=assemble("prefix",""".intel_syntax noprefix
.text
pop rcx
pop rax
pop rdx
test rcx,rcx
jnz nonzero
test dl,1
cmove rax,rcx
jmp finish
nonzero:
cmp rdx,1
ja general
cmovb rax,rdx
jmp finish
.org 0x20,0x90
general:
.org 0x9f,0x90
finish:
""");assert len(p)==0x9f
        for name in variants:
            b=bytearray(base)
            if name in ("zero","both"):b[:0x20]=p[:0x20]
            if name in ("mask","both"):
                assert b[0x36:0x38]==b"\x74\x0b";b[0x37]=0x0f
            assert (len(b),hashlib.sha256(b).hexdigest())==PINS[name]
            Path(name+".bin").write_bytes(b);print("S182_PIN",name,len(b),hashlib.sha256(b).hexdigest(),flush=True)
    else:raise ValueError(mode)
    s=[".intel_syntax noprefix",".text"]
    for name in ("base",*variants):
        s += [".global "+name,name+":","push rdi","push rsi","push rdx",f'.incbin "{name}.bin"',"pop rax","ret"]
        a=original.index("abi_base:");z=original.index(".global u2",a)
        frag=original[a:z].replace("abi_base:",f"abi_{name}:").replace("base.bin",name+".bin").replace("fail_base","fail_"+name).replace("done_base","done_"+name)
        s += [".global abi_"+name,frag]
    s += [original[original.index(".section .rodata"):]]
    Path("wrap.S").write_text("\n".join(s))
def main():
    mode=sys.argv[1];cc=os.environ["CC"];assert cc in ("gcc","clang")
    cwd=Path.cwd();aff=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(aff)})
    try:
        with tempfile.TemporaryDirectory(prefix="s181-native-") as t:
            os.chdir(t);generate(mode)
            subprocess.run([cc,"-shared","-fPIC","wrap.S","-o","probe.so"],check=True)
            subprocess.run([sys.executable,ROOT/"s181_native_test.py",mode,"probe.so"],check=True,timeout=180)
    finally:os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
