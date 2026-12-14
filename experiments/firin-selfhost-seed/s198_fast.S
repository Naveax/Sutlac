 .intel_syntax noprefix
.text
pop rcx
pop rax
pop rdx
cmp rdx,1
ja nontrivial
cmovb rax,rdx
jmp quick_finish
nontrivial:
test rcx,rcx
jnz nonzero
test dl,1
cmove rax,rcx
jmp quick_finish
nonzero:
mov rdi,rcx
neg rdi
cmovs rdi,rcx
lea rsi,[rdi-1]
test rdi,rsi
jnz admission
cmp rdi,rcx
je normalized_fast
lea rsi,[rdx-1]
imul rsi,rcx
add rax,rsi
normalized_fast:
cmp rdi,1
jne wider
/* No shift or low residue for magnitude one. */
xor esi,esi
lea rdi,[rax+rdx]
mov rdx,rax
xor rdx,rdi
shr rdx,1
and edx,1
dec rax
test al,1
cmovnz rax,rsi
dec rdi
test dil,1
cmovnz rdi,rsi
xor rax,rdi
xor rax,rdx
jmp quick_finish
wider:
lea rsi,[rdi-1]
and rsi,rax
test dl,1
jnz residue_fast
xor esi,esi
residue_fast:
bsf rcx,rdi
shr rax,cl
lea rdi,[rax+rdx]
mov rdx,rax
xor rdx,rdi
shr rdx,1
and edx,1
test al,1
jz even_start
dec rax
xor rdx,rax
even_start:
test dil,1
jz even_end
dec rdi
xor rdx,rdi
even_end:
shl rdx,cl
mov rax,rdx
xor rax,rsi
quick_finish:
push rax
jmp finish
base_entry:
.incbin "base.bin",174,1122
jmp finish
admission:
    push rdx
    push rax
    push rcx
    mov rax,[rsp]
    mov rcx,rax
    neg rcx
    test rax,rax
    cmovs rax,rcx
    mov rcx,rax
    neg rcx
    and rcx,rax
    mov rdx,rax
    sub rdx,rcx
    jz fallback
    xor edi,edi
    lea rsi,[rdx-1]
    test rdx,rsi
    jz eligible
    lea rdx,[rax+rcx]
    test rdx,rdx
    jz fallback
    lea rsi,[rdx-1]
    test rdx,rsi
    jnz fallback
    mov edi,1
eligible:
    bsf rsi,rcx
    bsf rdx,rdx
    cmp rdx,rsi
    jbe fallback
    push rbx
    push r8
    push r9
    push r10
    push r11
    push r12
    push r13
    push r14
    push r15
    mov r8,[rsp+88]
    mov r9,[rsp+80]
    mov r10,rax
    mov r11,rsi
    mov r12,rdx
    mov r13,rdi
    mov rcx,r12
    sub rcx,r11
    mov rdx,1
    shl rdx,cl
    cmp r8,rdx
    ja restore_fallback
    mov rax,[rsp+72]
    test rax,rax
    jns normalized
    lea rcx,[r8-1]
    imul rcx,rax
    add r9,rcx
normalized:
    mov rcx,r12
    mov r14,1
    shl r14,cl
    dec r14
    mov rax,r9
    and rax,r14
    test r13,r13
    jnz first_count
    xor rax,r14
first_count:
    mov rcx,r11
    shr rax,cl
    inc rax
    cmp rax,r8
    cmova rax,r8
    mov r15,rax
    mov rdi,r15
    mov rsi,r9
    call segment
    cmp r15,r8
    je restore_success
    push rax
    mov rdi,r8
    sub rdi,r15
    mov rsi,r15
    imul rsi,r10
    add rsi,r9
    call segment
    pop rdx
    xor rax,rdx
restore_success:
    pop r15
    pop r14
    pop r13
    pop r12
    pop r11
    pop r10
    pop r9
    pop r8
    pop rbx
    add rsp,24
    push rax
    jmp finish
restore_fallback:
    pop r15
    pop r14
    pop r13
    pop r12
    pop r11
    pop r10
    pop r9
    pop r8
    pop rbx
    jmp fallback
/* XOR [0,t). Clobbers the two explicitly named temporaries. */
.macro PREFIX value,t1,t2
    mov \t1,\value
    shr \t1,1
    and \t1,1
    lea \t2,[\value-1]
    and \value,1
    neg \value
    and \value,\t2
    xor \value,\t1
.endm
segment:
    mov rax,rsi
    and rax,r14
    test r13,r13
    jz low_normalized
    lea rdx,[rdi-1]
    mov rcx,r11
    shl rdx,cl
    sub rax,rdx
low_normalized:
    mov rcx,r11
    mov rdx,rax
    shr rdx,cl
    mov rbx,rdx
    lea rax,[rdx+rdi]
    PREFIX rax,rcx,rdx
    PREFIX rbx,rcx,rdx
    xor rax,rbx
    mov rcx,r11
    shl rax,cl
    mov rbx,rax
    mov rax,1
    shl rax,cl
    dec rax
    and rax,rsi
    test dil,1
    jz residue_done
    xor rbx,rax
residue_done:
    and rbx,r14
    mov rax,rsi
    mov rcx,r12
    shr rax,cl
    mov rsi,rax
    add rax,rdi
    PREFIX rax,rcx,rdx
    PREFIX rsi,rcx,rdx
    xor rax,rsi
    mov rcx,r12
    shl rax,cl
    xor rax,rbx
    ret
fallback:
    pop rcx
    pop rax
    pop rdx
    jmp base_entry
.balign 8,0x90
finish:
