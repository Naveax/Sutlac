"""S174 rejected native prefix trials. Test/development only; no production emitter.
Rebuild exact S171 prefix alternatives with GNU assembler and verify SHA256.
Independent scalar/full-u64 oracle and randomized local benchmark; do not
compare these wrapper timings with frozen ELF/rival measurements.
"""
from pathlib import Path
import ctypes as C, hashlib, os, random, re, struct, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
MASK=(1<<64)-1
PINS={"base":"0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547",
"paira":"a026df9f061cb4db4f142b1d02242e0c4b7e7608f3816fcfdc36bab4622e663f",
"pairb":"465c0c54fdee4ed02d35dd3074241953e5dfbfa456339d9d133be2301cf3c499",
"pairtwo":"0edf4d74d8cce3c7e8c26c90aebbea6b68162d561b922b784b6c91f71c562796",
"direct":"6f398de5286e3fe10e17ff1c952b1cc79b76869a15448ca9df8bfa71a5e8f954"}
PREFIX=""".intel_syntax noprefix
.text
start:
 pop rcx
 pop rax
 pop rdx
 cmp rdx,1
 ja more
 cmovb rax,rdx
 jmp done
more:
non2:
 test rcx,rcx
 jne nonzero
 test dl,1
 cmove rax,rcx
 jmp done
nonzero:
 mov rdi,rcx
 neg rdi
 cmovs rdi,rcx
 lea rsi,[rdi-1]
 test rdi,rsi
 jne general
 cmp rdi,rcx
 je positive
 lea rsi,[rdx-1]
 imul rsi,rcx
 add rax,rsi
positive:
 lea rsi,[rdi-1]
 and rsi,rax
 test dl,1
 jne odd
 xor esi,esi
odd:
 bsf rcx,rdi
 shr rax,cl
 lea rdi,[rax+rdx-1]
"""
TAIL=""" shl rax,cl
 xor rax,rsi
done:
 push rax
 .byte 0xe9
 .long 0x510-(.-start+4)
 .org 0xae,0x90
general:
"""
FORMA=""" test al,1
 jnz odd_start
 xor eax,eax
 test dl,1
 cmovne rax,rdi
 jmp pairs
odd_start:
 test dl,1
 jnz pairs
 xor rax,rdi
 xor edx,2
pairs:
 shr edx,1
 and edx,1
 xor rax,rdx
"""
FORMB=""" test dl,1
 jnz odd_count
 test al,1
 jz even_start
 xor rax,rdi
 xor edx,2
 jmp pairs
even_start:
 xor eax,eax
 jmp pairs
odd_count:
 test al,1
 cmove rax,rdi
pairs:
 shr edx,1
 and edx,1
 xor rax,rdx
"""
def generate():
    src=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
    matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(matches)==1
    base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in matches[0].splitlines())
    assert len(base)==1296
    Path("base.bin").write_bytes(base)
    for name,form in [("paira",FORMA),("pairb",FORMB),("pairtwo",FORMA)]:
        p=PREFIX+form+TAIL
        if name=="pairtwo":p=p.replace("non2:\n"," cmp rdx,2\n jne non2\n lea rsi,[rax+rcx]\n xor rax,rsi\n jmp done\nnon2:\n")
        Path(name+".S").write_text(p)
        subprocess.run(["gcc","-c",name+".S","-o",name+".o"],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",name+".o",name+".pre"],check=True)
        a=Path(name+".pre").read_bytes()+base[0xae:];assert len(a)==1296
        Path(name+".bin").write_bytes(a)
    a=bytearray(base)
    assert a[:18].hex()=="59585a4883fa017709480f42c2e98d000000"
    a[6]=2
    a[9:18]=b"\xe9"+struct.pack("<i",len(base)-14)+b"\x90"*4
    start=len(a)
    a+=bytes.fromhex("740b84d2480f44c2e9")+struct.pack("<i",0x9f-(start+13))+bytes.fromhex("4801c14831c8e9")+struct.pack("<i",0x9f-(start+24))
    assert len(a)==1320
    for off in (0xa0,0x3bf,0x3cb):
        assert a[off]==0xe9;struct.pack_into("<i",a,off+1,len(a)-off-5)
    Path("direct.bin").write_bytes(a)
    for name,pin in PINS.items():
        data=Path(name+".bin").read_bytes()
        assert hashlib.sha256(data).hexdigest()==pin
        print("S174_PIN",name,len(data),pin,flush=True)
def wrappers(names,file):
    s=[".text"]
    for name in names:s+=[".global "+name,name+":","push %rdi","push %rsi","push %rdx",f'.incbin "{name}.bin"',"pop %rax","ret"]
    s+=['.section .note.GNU-stack,"",@progbits']
    Path(file).write_text("\n".join(s)+"\n")
def floor_sum(n,m,a,b):
    result=0
    while True:
        if a>=m:result+=(n-1)*n*(a//m)//2;a%=m
        if b>=m:result+=n*(b//m);b%=m
        y=a*n+b
        if y<m:return result
        n,b=divmod(y,m);m,a=a,m
def oracle(n,x,a):return sum((floor_sum(n,1<<k,a,x)&1)<<k for k in range(64))
def full():
    r=random.Random(174);rows=set()
    for n in (0,1,2,3,4,127,256,32768,32769,1<<32,1<<63,MASK-1,MASK):
        for k in range(64):
            a=1<<k;rows.add((n,r.getrandbits(64),a));rows.add((n,r.getrandbits(64),(-a)&MASK))
    for i in range(384):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
    rows=sorted(rows)
    wrappers(PINS,"all.S")
    subprocess.run(["gcc","-shared","-fPIC","all.S","-o","all.so"],check=True)
    lib=C.CDLL(str(Path("all.so").resolve()));fs=[]
    for name in PINS:
        fn=getattr(lib,name);fn.argtypes=[C.c_uint64]*3;fn.restype=C.c_uint64;fs.append(fn)
    for row in rows:
        want=oracle(*row)
        if row[0]<1000:
            scalar=0
            for i in range(row[0]):scalar^=(row[1]+i*row[2])&MASK
            assert scalar==want
        for name,fn in zip(PINS,fs):assert fn(*row)==want,(name,row,want,fn(*row))
    print("S174_FULL_U64",len(rows),len(rows)*len(fs),"PASS",flush=True)
def main():
    cwd=Path.cwd();affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix="s174-prefix-") as d:
        try:
            os.chdir(d);os.sched_setaffinity(0,{min(affinity)})
            generate();full()
            for cc in ("gcc","clang"):
                for name,variants in [("pairs",("base","paira","pairb","pairtwo")),("direct",("base","direct"))]:
                    wrappers(variants,"wrap.S")
                    flags=[cc,"-O3","-march=x86-64","-Wall","-Wextra","-Werror"]
                    if name=="direct":flags+=["-DDIRECT"]
                    subprocess.run(flags+[ROOT/"s174_prefix_probe.c","wrap.S","-o","probe"],check=True)
                    print("S174_RUN",cc,name,flush=True)
                    subprocess.run(["./probe"],check=True,timeout=120)
        finally:
            os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
