.intel_syntax noprefix
.text
/* Stack operands: n,i,x. Only RAX,RCX,RDX,RSI,RDI are caller-clobbered. */
.macro STEP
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
.macro INV op,count
 mov rcx,rax
 \op rcx,\count
 xor rax,rcx
.endm
pop rax
pop rsi
pop rdx
cmp rdx,rsi
jbe done
sub rdx,rsi
test rax,rax
jz done
cmp rdx,-1
je done
cmp rdx,16
ja inverse_check
forward_short:
 STEP
 dec rdx
 jnz forward_short
 jmp done
inverse_check:
mov rsi,rdx
not rsi
cmp rsi,2
ja long_jump
inverse_short:
 INV shl,17
 INV shl,34
 INV shr,7
 INV shr,14
 INV shr,28
 INV shr,56
 INV shl,13
 INV shl,26
 INV shl,52
 dec rsi
 jnz inverse_short
 jmp done
long_jump:
 push r8
 push r9
 push r10
 push r12
 lea r12,[rip+coeff]
 mov rcx,rdx
 shr rcx,32
 jz window_loop
 mov rcx,rsi
 shr rcx,32
 jz reverse
 /* Number of nonzero forward digits minus nonzero reverse digits. */
 mov r8,rdx
 xor r9d,r9d
 mov r10d,((64+WIDTH-1)/WIDTH)
count_loop:
 mov edi,r8d
 and edi,(1<<WIDTH)-1
 cmp edi,1
 sbb r9d,0
 cmp edi,(1<<WIDTH)-1
 sete cl
 movzx ecx,cl
 add r9d,ecx
 shr r8,WIDTH
 dec r10d
 jnz count_loop
 test r9d,r9d
 jle window_loop
reverse:
 mov rdx,rsi
 add r12,((64+WIDTH-1)/WIDTH)*((1<<WIDTH)-1)*8
window_loop:
 .if SKIP
 bsf rcx,rdx
 .if WIDTH==3
 imul ecx,ecx,43
 shr ecx,7
 imul r10,rcx,56
 lea ecx,[rcx+rcx*2]
 .else
 and ecx,-WIDTH
 mov r10,rcx
 .if WIDTH==2
 shr r10,1
 imul r10,r10,24
 .else
 shr r10,2
 imul r10,r10,120
 .endif
 .endif
 add r12,r10
 shr rdx,cl
 .endif
 mov r8d,edx
 and r8d,(1<<WIDTH)-1
 jz next_window
 mov rsi,[r12+r8*8-8]
 xor edi,edi
poly_loop:
 .rept UNROLL
 .if MASKED
 shr rsi,1
 sbb r8,r8
 and r8,rax
 xor rdi,r8
 .else
 test sil,1
 jz 1f
 xor rdi,rax
1:
 shr rsi,1
 .endif
 STEP
 .endr
 test rsi,rsi
 jnz poly_loop
 mov rax,rdi
next_window:
 add r12,((1<<WIDTH)-1)*8
 shr rdx,WIDTH
 jnz window_loop
 pop r12
 pop r10
 pop r9
 pop r8
done:
 push rax
 jmp finish
.if SPLIT
finish:
.pushsection .rodata,"a",@progbits
.endif
.balign 8,0x90
coeff:
.if WIDTH==2
.incbin "compact2.bin"
.elseif WIDTH==3
.incbin "compact3.bin"
.elseif WIDTH==4
.incbin "compact4.bin"
.else
.error "invalid WIDTH"
.endif
.if SPLIT
.popsection
.else
finish:
.endif
