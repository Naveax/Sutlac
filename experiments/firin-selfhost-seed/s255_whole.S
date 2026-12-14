.intel_syntax noprefix
.text
/* Exact experimental OP50: stack n,i,x -> T^max(0,n-i)(x).
 * No optional ISA, external memory or calls. All table addresses are RIP-local.
 * All non-scratch registers restored; caller's stack shape is preserved. */
pop rdi
pop rsi
pop rax
push rbx
push r8
push r9
push r10
push r11
push r12
push r13
push r14
push r15
mov r9,rdi
cmp rax,rsi
jbe return_x
test r9,r9
jz return_x
sub rax,rsi
mov r8,rax
cmp r8,-1
je return_x
cmp r8,16
jbe direct
mov r14,-1
sub r14,r8
cmp r14,3
jb inverse
lea r12,[rip+table]
/* For wide sparse exponents only: select fewer nonzero radix groups. */
mov rax,r8
mov ecx,0xffffffff
cmp rax,rcx
jbe selected
lea rcx,[r8-1]
test rcx,r8
jz selected
xor r15d,r15d
count_fwd:
mov edx,eax
and edx,MASK
cmp edx,1
sbb r15d,-1
shr rax,RADIX
jnz count_fwd
mov rax,r14
xor r13d,r13d
count_rev:
mov edx,eax
and edx,MASK
cmp edx,1
sbb r13d,-1
shr rax,RADIX
jnz count_rev
cmp r13d,r15d
jae selected
mov r8,r14
add r12,GROUPS*STRIDE
selected:
mov r10,1
mov r11,0x13ed4a358913201
next_digit:
.if SPARSE
bsf rax,r8
.if RADIX==3
imul eax,eax,171
shr eax,9
.else
shr eax,2
.endif
test eax,eax
jz digit
mov ecx,eax
imul eax,eax,STRIDE
add r12,rax
.if RADIX==3
lea ecx,[rcx+rcx*2]
.else
shl ecx,2
.endif
shr r8,cl
.endif
digit:
mov eax,r8d
and eax,MASK
jz advance
mov rsi,[r12+rax*8]
cmp r10,1
jne multiply
mov r10,rsi
jmp advance
multiply:
cmp rsi,1
je advance
mov rdi,r10
cmp rsi,rdi
jbe mul_start
xchg rsi,rdi
mul_start:
xor eax,eax
mul_loop:
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
shl rdi,1
sbb rdx,rdx
and rdx,r11
xor rdi,rdx
test rsi,rsi
jnz mul_loop
mov r10,rax
advance:
add r12,STRIDE
shr r8,RADIX
jnz next_digit
mov rdi,r9
mov rsi,r10
xor eax,eax
test rsi,rsi
jz finish
.macro step
mov rcx,rdi
shl rcx,13
xor rdi,rcx
mov rcx,rdi
shr rcx,7
xor rdi,rcx
mov rcx,rdi
shl rcx,17
xor rdi,rcx
.endm
apply_loop:
.rept 4
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
test rsi,rsi
jz finish
step
.endr
jmp apply_loop
direct:
mov rdi,r9
direct_loop:
step
dec r8
jnz direct_loop
mov rax,rdi
jmp finish
inverse:
mov rdi,r9
inverse_loop:
.irp k,17,34
mov rcx,rdi
shl rcx,\k
xor rdi,rcx
.endr
.irp k,7,14,28,56
mov rcx,rdi
shr rcx,\k
xor rdi,rcx
.endr
.irp k,13,26,52
mov rcx,rdi
shl rcx,\k
xor rdi,rcx
.endr
dec r14
jnz inverse_loop
mov rax,rdi
jmp finish
return_x:
mov rax,r9
finish:
pop r15
pop r14
pop r13
pop r12
pop r11
pop r10
pop r9
pop r8
pop rbx
push rax
jmp after_table
.balign 8,0x90
table:
/* TABLE_WORDS */
after_table:
.balign 8,0x90
