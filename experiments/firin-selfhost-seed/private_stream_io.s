.intel_syntax noprefix
.text
.global readword, writeword, finish, flush
readword:
    cmp r15, 8
    jae have
    mov rdx, r15
    lea rsi, [r13+r14]
    mov rdi, r13
    mov rcx, rdx
    cld
    rep movsb
    xor r14d, r14d
refill:
    xor eax, eax
    xor edi, edi
    lea rsi,[r13+r15]
    mov edx,4096
    sub rdx,r15
    syscall
    cmp rax,-4
    je refill
    test rax,rax
    jle badread
    add r15,rax
    cmp r15,8
    jb refill
have:
    mov rax,[r13+r14]
    add r14,8
    sub r15,8
    ret
badread:
    mov edi,74
    jmp finish
writeword:
    mov [r13+rbx+4096],rax
    add rbx,8
    cmp rbx,4096
    je flush
    ret
finish:
    push rdi
    call .Lflush
    pop rdi
    mov eax,60
    syscall
    ud2
.Lflush:
flush:
    test rbx,rbx
    je done
    lea rsi,[r13+4096]
    mov rdx,rbx
more:
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je more
    test rax,rax
    jle badwrite
    add rsi,rax
    sub rdx,rax
    jne more
    xor ebx,ebx
done:
    ret
badwrite:
    mov edi,74
    mov eax,60
    syscall
    ud2
.p2align 3,0x90
