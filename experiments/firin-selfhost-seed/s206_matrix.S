/* Small scalar matrix engine, stack n,i,x; no optional ISA. */
.intel_syntax noprefix
.text
.macro STEP206
 mov rcx,rax
 shl rcx,13
 xor rax,rcx
 mov rcx,rax
 shr rcx,7
 xor rax,rcx
 mov rcx,rax
 shl rcx,17
 xor rax,rcx
.endm
pop rax
pop rsi
pop rdx
cmp rdx,rsi
jbe done206
sub rdx,rsi
test rax,rax
jz done206
cmp rdx,-1
je done206
cmp rdx,16
ja large206
short206:
 STEP206
 dec rdx
 jnz short206
 jmp done206
large206:
 push r8
 push r9
 push r10
 push r12
 lea r12,[rip+matrix206]
 mov rsi,rdx
 not rsi
 /* Portable SWAR popcount of forward count. Reverse only above 32. */
 mov r8,rdx
 mov rcx,r8
 shr rcx,1
 mov r9,0x5555555555555555
 and rcx,r9
 sub r8,rcx
 mov r9,0x3333333333333333
 mov rcx,r8
 shr rcx,2
 and r8,r9
 and rcx,r9
 add r8,rcx
 mov rcx,r8
 shr rcx,4
 add r8,rcx
 mov r9,0x0f0f0f0f0f0f0f0f
 and r8,r9
 mov r9,0x0101010101010101
 imul r8,r9
 shr r8,56
 cmp r8,32
 jbe forward206
 mov rdx,rsi
 add r12,32768
forward206:
 bsf rcx,rdx
 mov r10,rdx
 dec r10
 and rdx,r10
 shl rcx,9
 lea rsi,[r12+rcx]
 xor edi,edi
 test rax,rax
 jz mapped206
apply206:
 bsf rcx,rax
 xor rdi,[rsi+rcx*8]
 lea r9,[rax-1]
 and rax,r9
 jnz apply206
mapped206:
 mov rax,rdi
 test rdx,rdx
 jnz forward206
 pop r12
 pop r10
 pop r9
 pop r8
done206:
 push rax
 jmp finish206
finish206:
.pushsection .rodata,"a",@progbits
.balign 64
matrix206:
.incbin "matrix206.bin"
.popsection
