.intel_syntax noprefix
.text
/* Exact experimental OP50: stack n,i,x -> T^max(0,n-i)(x).
 * No optional ISA, external memory or calls. All table addresses are RIP-local.
 * All non-scratch registers restored; caller's stack shape is preserved. */
pop rdi
pop rsi
pop rax
/* Empty and small cases bypass all register saves. */
cmp rax,rsi
jbe early
test rdi,rdi
jz early
sub rax,rsi
cmp rax,-1
je early
cmp rax,16
ja long_path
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
early_loop:
step
dec rax
jnz early_loop
early:
push rdi
jmp after_table
long_path:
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
mov r8,rax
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
.if FASTSELECT
/* Number of nonzero nibbles = sum of one bit per nibble. */
/* Accumulate sixteen isolated nibble bits with multiply; maximum sum 16. */
.macro count16 dst
mov rcx,rax
shr rcx,2
or rax,rcx
mov rcx,rax
shr rcx,1
or rax,rcx
mov rcx,0x1111111111111111
and rax,rcx
mov rcx,rax
shr rcx,4
add rax,rcx
mov rcx,0x0303030303030303
and rax,rcx
mov rcx,0x0101010101010101
imul rax,rcx
shr rax,56
mov \dst,eax
.endm
count16 r15d
mov rax,r14
count16 r13d
.else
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
.endif
cmp r13d,r15d
jae selected
mov r8,r14
add r12,GROUPS*STRIDE
selected:
mov r10,1
mov r11,0x13ed4a358913201
.if RED2
lea rbx,[rip+reduce2]
.endif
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
.if RED2
/* Compute two-bit modular shift from the top two bits. */
mov rcx,rdi
shl rcx,1
sbb rdx,rdx
and rdx,r11
xor rcx,rdx
mov edx,esi
and edx,1
neg rdx
and rdx,rdi
xor rax,rdx
mov edx,esi
shr edx,1
and edx,1
neg rdx
and rdx,rcx
xor rax,rdx
mov rdx,rdi
shr rdx,62
shl rdi,2
xor rdi,[rbx+rdx*8]
shr rsi,2
jnz mul_loop
.else
.if MUL2
/* Two bit reduction per iteration, preserving the exact polynomial ring. */
mov edx,esi
and edx,1
neg rdx
and rdx,rdi
xor rax,rdx
mov rcx,rdi
shl rcx,1
sbb rdx,rdx
and rdx,r11
xor rcx,rdx
mov edx,esi
shr edx,1
and edx,1
neg rdx
and rdx,rcx
xor rax,rdx
mov rdi,rcx
shl rdi,1
sbb rdx,rdx
and rdx,r11
xor rdi,rdx
shr rsi,2
jnz mul_loop
.else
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
.endif
.endif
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
apply_loop:
.if APPLY2
/* Select both terms, then advance by two T steps. */
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
step
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
test rsi,rsi
jz finish
step
jmp apply_loop
.else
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
.endif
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
reduce2:
.quad 0,0x13ed4a358913201,0x27da946b1226402,0x3437de5e9b35603
.balign 8,0x90
table:
/* TABLE_WORDS */
after_table:
.balign 8,0x90
