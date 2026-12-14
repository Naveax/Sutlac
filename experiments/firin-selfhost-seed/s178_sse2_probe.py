"""S178 test-only portable SSE2 vector geometry. No new emitter or ISA dispatch.
Generated from exact S171 opcode. Timings are independent wrapper probes only.
"""
from pathlib import Path
import hashlib,struct,subprocess,os,re,tempfile,ctypes,random
ROOT=Path(__file__).resolve().parent
PINS={'base':(1296,'0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547'),
'u2':(1336,'023a8d9654346652403526d59dbec9f1939e223cced5521b2c9b4cbc38e1294f'),
'u4':(1416,'78750d41fca37f2e7351bbdabc08818c3ad059a3c8bd383c08db739a66ac328d'),
'l6':(1456,'2b75f3c4517f8ac8ac303517ad7ec7c891c31dada6f686c7490bb8314d9afdd7'),
'l7':(1528,'716bd131e185b924d67f3d611bec158fb662eead608adb849573ca4553f080b7')}
def generate():
    src=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
    matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
    assert len(matches)==1
    base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in matches[0].splitlines())
    assert (len(base),hashlib.sha256(base).hexdigest())==PINS['base']
    Path('base.bin').write_bytes(base)
    variants={'u2':(4,2),'u4':(4,4),'l6':(6,1),'l7':(7,1)}
    Path('prefix.bin').write_bytes(base[:0x3d0])
    for name,(lanes,unroll) in variants.items():
        step=2*lanes;regs=step+1;save=regs*16;stride=step*unroll
        s=['.intel_syntax noprefix','.text','start:','.incbin "prefix.bin"','vector:',f'sub rsp,{save}']
        s += [f'movdqu [rsp+{i*16}],xmm{i}' for i in range(regs)]
        s += ['movq xmm0,r13','lea rax,[r13+r14]','movq xmm1,rax','punpcklqdq xmm0,xmm1','lea rax,[r14+r14]',f'movq xmm{step},rax',f'punpcklqdq xmm{step},xmm{step}']
        for i in range(1,lanes):s += [f'movdqa xmm{i},xmm{i-1}',f'paddq xmm{i},xmm{step}']
        s += [f'imul rax,r14,{step}',f'movq xmm{step},rax',f'punpcklqdq xmm{step},xmm{step}']
        if stride&(stride-1)==0:s += ['mov ecx,r12d',f'and ecx,{stride-1}',f'shr r12,{stride.bit_length()-1}']
        else:s += ['mov rax,r12','xor edx,edx',f'mov ecx,{stride}','div rcx','mov r12,rax','mov ecx,edx']
        s += [f'pxor xmm{lanes+i},xmm{lanes+i}' for i in range(lanes)]+['loop:']
        for _ in range(unroll):
            for i in range(lanes):s += [f'pxor xmm{lanes+i},xmm{i}',f'paddq xmm{i},xmm{step}']
        s += ['dec r12','jnz loop']
        for i in range(1,lanes):s += [f'pxor xmm{lanes},xmm{lanes+i}']
        s += ['movq r13,xmm0',f'movdqa xmm0,xmm{lanes}','psrldq xmm0,8',f'pxor xmm0,xmm{lanes}','movq rbx,xmm0']
        s += [f'movdqu xmm{i},[rsp+{i*16}]' for i in range(regs)]
        s += [f'add rsp,{save}','test ecx,ecx','jz restore','tail:','xor rbx,r13','add r13,r14','dec ecx','jnz tail','restore:','.byte 0xe9','.long 0x3aa-(.-start+4)','.balign 8,0x90']
        Path(name+'.S').write_text('\n'.join(s)+'\n')
        subprocess.run(['gcc','-c',name+'.S','-o',name+'.o'],check=True);subprocess.run(['objcopy','-O','binary','-j','.text',name+'.o',name+'.raw'],check=True)
        a=bytearray(Path(name+'.raw').read_bytes());assert a[:0x3d0]==base[:0x3d0]
        for off in (0xa0,0x3bf,0x3cb):assert a[off]==0xe9;struct.pack_into('<i',a,off+1,len(a)-off-5)
        assert (len(a),hashlib.sha256(a).hexdigest())==PINS[name]
        Path(name+'.bin').write_bytes(a);print('S178_PIN',name,len(a),hashlib.sha256(a).hexdigest(),flush=True)
    s=['.intel_syntax noprefix','.text']
    for name in ['base',*variants]:
        s += ['.global '+name,name+':','push rdi','push rsi','push rdx',f'.incbin "{name}.bin"','pop rax','ret']
        s += ['.global abi_'+name,'abi_'+name+':','push rbp','push rbx','push r12','push r13','push r14','push r15','sub rsp,16','mov rbp,rsp','mov qword ptr [rsp],0x12345678','mov qword ptr [rsp+8],0x76543210','push rdi','push rsi','push rdx']
        regs=['rbx']+[f'r{i}' for i in range(8,16)]
        for i,r in enumerate(regs):s += [f'mov {r},{1192960+i*257}']
        for i in range(16):s += [f'movdqu xmm{i},[rip+sentinel{i}]']
        s += [f'.incbin "{name}.bin"','pop rax','cmp rsp,rbp','jne fail_'+name,'cmp qword ptr [rsp],0x12345678','jne fail_'+name,'cmp qword ptr [rsp+8],0x76543210','jne fail_'+name]
        for i,r in enumerate(regs):s += [f'cmp {r},{1192960+i*257}','jne fail_'+name]
        for i in range(16):s += [f'pcmpeqb xmm{i},[rip+sentinel{i}]',f'pmovmskb eax,xmm{i}','cmp eax,65535','jne fail_'+name]
        s += ['mov eax,1','jmp done_'+name,'fail_'+name+':','xor eax,eax','done_'+name+':','mov rsp,rbp','add rsp,16','pop r15','pop r14','pop r13','pop r12','pop rbx','pop rbp','ret']
    s += ['.section .rodata','.balign 16']
    for i in range(16):s += [f'sentinel{i}:','.byte '+','.join(str((i*13+j*37+19)%256) for j in range(16))]
    s += ['.section .note.GNU-stack,"",@progbits'];Path('wrap.S').write_text('\n'.join(s)+'\n')
def full():
    subprocess.run(['gcc','-shared','-fPIC','wrap.S','-o','probe.so'],check=True)
    lib=ctypes.CDLL(str(Path('probe.so').resolve()));fs=[];abi=[]
    for n in ('base','u2','u4','l6','l7'):
        f=getattr(lib,n);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;fs.append(f)
        f=getattr(lib,'abi_'+n);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_int;abi.append(f)
    M=2**64-1
    def floor_sum(n,m,a,b):
        s=0
        while True:
            q,a=divmod(a,m);s+=n*(n-1)//2*q
            q,b=divmod(b,m);s+=n*q
            y=a*n+b
            if y<m:return s
            n,b=divmod(y,m);m,a=a,m
    r=random.Random(178);rows=set()
    for n in (0,1,2,255,256,32768,32769,2**32,2**63,M-1,M):
        for k in range(64):
            for a in (1<<k,(-(1<<k))&M):rows.add((n,r.getrandbits(64),a))
    for _ in range(640):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
    assert len(rows)==2048
    for row in sorted(rows):
        n,x,a=row;want=sum((floor_sum(n,1<<b,a,x)&1)<<b for b in range(64))
        for f,g in zip(fs,abi):assert f(*row)==want,(row,want);assert g(*row)==1,row
    print('FULL_U64',len(rows),'ORACLE',len(rows)*5,'ABI',len(rows)*5,'PASS',flush=True)
def main():
    cc=os.environ.get("CC","gcc");assert cc in ("gcc","clang")
    cwd=Path.cwd();affinity=os.sched_getaffinity(0)
    with tempfile.TemporaryDirectory(prefix="s178-sse2-") as d:
        try:
            os.chdir(d);os.sched_setaffinity(0,{min(affinity)})
            generate()
            subprocess.run([cc,"-O3","-Wall","-Wextra","-Werror","-march=x86-64",ROOT/"s178_sse2_probe.c","wrap.S","-o","probe"],check=True)
            subprocess.run(["./probe"],check=True,timeout=120)
            full()
        finally:
            os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
