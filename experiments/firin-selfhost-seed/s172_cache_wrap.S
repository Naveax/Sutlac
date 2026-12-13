.intel_syntax noprefix
.text
.type op_candidate,@function
op_candidate:
 push rdi
 push rsi
 push rdx
 .incbin "candidate.bin"
 pop rax
 ret
.type op_base,@function
op_base:
 push rdi
 push rsi
 push rdx
 .incbin "base.bin"
 pop rax
 ret
.global cold
cold:
 push rbp
 mov rbp,rsp
 sub rsp,544
 mov dword ptr [rbp-536],ecx
 call op_candidate
 leave
 ret
.global cold_state
cold_state:
 push rbp
 mov rbp,rsp
 sub rsp,544
 mov dword ptr [rbp-536],ecx
 call op_candidate
 mov eax,dword ptr [rbp-536]
 leave
 ret
.macro BATCH name,fn
.global \name
\name:
 push rbp
 mov rbp,rsp
 sub rsp,544
 mov dword ptr [rbp-536],r8d
 push rbx
 push r12
 push r13
 push r14
 push r15
 mov r12,rcx
 mov r13,rdi
 mov r14,rsi
 mov r15,rdx
 xor ebx,ebx
 test r12,r12
 jz 2f
1:
 mov rdi,r13
 mov rsi,r14
 mov rdx,r15
 call \fn
 xor rbx,rax
 inc r14
 dec r12
 jnz 1b
2:
 mov rax,rbx
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbx
 leave
 ret
.endm
BATCH batch_base,op_base
BATCH batch_cached,op_candidate
.section .note.GNU-stack,"",@progbits
