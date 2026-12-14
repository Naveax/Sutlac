"""S179 closed-form opcode and clock-floor probe. Test-only, exact S171 base."""
from pathlib import Path
import hashlib,subprocess,re,os,tempfile,sys
from s178_sse2_probe import generate as generate_s178
ROOT=Path(__file__).resolve().parent
PINS={'branch':'e93c77079e3b0442ba33eb6f0bb5175c5c48f65b536d274a6cbf189fd7904041','cmov':'238871745580f7c7e8bf7c1f57e636fc2dbb9c30744b02ee54576f059bedabd2','parity':'ba3c55e489a3fefa0e2adae8ff782c8f1171d69a73c2971d9b12db3c578fc7c8'}
def generate():
    generate_s178()
    base=Path('base.bin').read_bytes();original=Path('wrap.S').read_text()
    assert hashlib.sha256(base).hexdigest()=='0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547'
    variants={
'branch':'''lea rdi,[rax+rdx]
mov rdx,rax
xor rdx,rdi
shr rdx,1
and edx,1
test al,1
jz qeven
xor rdx,rax
xor rdx,1
qeven:
test dil,1
jz eeven
xor rdx,rdi
xor rdx,1
eeven:
mov rax,rdx
shl rax,cl
xor rax,rsi''',
'cmov':'''lea rdi,[rax+rdx]
mov rdx,rax
xor rdx,rdi
shr rdx,1
and edx,1
push r8
xor r8d,r8d
test al,1
lea rax,[rax-1]
cmovz rax,r8
test dil,1
lea rdi,[rdi-1]
cmovz rdi,r8
pop r8
xor rax,rdi
xor rax,rdx
shl rax,cl
xor rax,rsi''',
'parity':'''lea rdi,[rax+rdx]
mov rdx,rax
xor rdx,rdi
test dl,1
jnz oddn
test al,1
jnz combine
xor eax,eax
jmp finish
oddn:
test al,1
cmovz rax,rdi
and rax,-2
jmp finish
combine:
xor rax,rdi
finish:
shr rdx,1
and edx,1
xor rax,rdx
shl rax,cl
xor rax,rsi'''}
    for name,s in variants.items():
        Path('part.S').write_text('.intel_syntax noprefix\n.text\n'+s+'\n')
        subprocess.run(['gcc','-c','part.S','-o','part.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text','part.o','part.bin'],check=True)
        v=Path('part.bin').read_bytes();assert len(v)<=0x9f-0x58,(name,len(v))
        b=base[:0x58]+v+b'\x90'*(0x9f-0x58-len(v))+base[0x9f:]
        assert len(b)==1296 and hashlib.sha256(b).hexdigest()==PINS[name]
        Path(name+'.bin').write_bytes(b);print('S179_PIN',name,len(v),PINS[name],flush=True)
    s=['.intel_syntax noprefix','.text']
    for n in ('base',*variants):
        s+=['.global '+n,n+':','push rdi','push rsi','push rdx',f'.incbin "{n}.bin"','pop rax','ret']
        a=original.index('abi_base:');z=original.index('.global u2',a)
        frag=original[a:z].replace('abi_base:',f'abi_{n}:').replace('base.bin',n+'.bin').replace('fail_base','fail_'+n).replace('done_base','done_'+n)
        s+=['.global abi_'+n,frag]
    s+=[original[original.index('.section .rodata'):]];Path('wrap.S').write_text('\n'.join(s))
def main():
    cc=os.environ.get('CC','gcc');assert cc in ('gcc','clang')
    mode=sys.argv[1];assert mode in ('closed','floor')
    cwd=Path.cwd();affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix='s179-') as d:
        try:
            os.chdir(d);os.sched_setaffinity(0,{min(affinity)});generate()
            flags=[cc,'-O3','-Wall','-Wextra','-Werror','-march=x86-64']
            if mode=='closed':
                subprocess.run(flags+[ROOT/'s179_closed.c','wrap.S','-o','probe'],check=True)
                subprocess.run(['./probe'],check=True,timeout=120)
                subprocess.run(flags+['-shared','-fPIC','wrap.S','-o','probe.so'],check=True)
                subprocess.run([sys.executable,ROOT/'s179_full.py'],check=True,timeout=120)
            else:
                subprocess.run(flags+['-shared','-fPIC',ROOT/'s179_floor.c','wrap.S','-o','floor.so'],check=True)
                subprocess.run([sys.executable,ROOT/'s179_floor_test.py'],check=True,timeout=120)
        finally:
            os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=='__main__':main()
