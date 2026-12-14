from pathlib import Path
s=['.intel_syntax noprefix','.text']
for name in ('tab44','skip44','compact34','skip34','swar44','guard44'):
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
s += ['.section .note.GNU-stack,"",@progbits'];Path('abi.S').write_text('\n'.join(s)+'\n')
