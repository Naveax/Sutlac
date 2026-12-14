.intel_syntax noprefix
.text
/* Stack a,b,mode -> result. Baseline x86-64 only, no CPUID or optional ISA.
 * Mode 0: GF(2) polynomial multiplication; 1: polynomial in T applied to x;
 * 2: direct T^b(x). Mode is compiler-owned, never an unchecked user argument.
 * Preserve non-scratch registers of the exact emitter template. */
pop rdx
pop rsi
pop rdi
cmp edx,1
je apply
cmp edx,2
je short_run
xor eax,eax
mov rcx,0x13ed4a358913201
test rsi,rsi
jz done
mul_loop:
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
shl rdi,1
sbb rdx,rdx
and rdx,rcx
xor rdi,rdx
test rsi,rsi
jnz mul_loop
jmp done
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
apply:
xor eax,eax
test rsi,rsi
jz done
apply_loop:
.rept UNROLL
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
test rsi,rsi
jz done
step
.endr
jmp apply_loop
short_run:
test rsi,rsi
jz short_done
short_loop:
step
dec rsi
jnz short_loop
short_done:
mov rax,rdi
done:
push rax
.balign 8,0x90
