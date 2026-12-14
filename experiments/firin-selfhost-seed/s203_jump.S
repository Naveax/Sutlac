.intel_syntax noprefix
.text
/* Stack operands n,i,x; static tables, no optional ISA. */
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
cmp rdx,4
ja inverse_check
forward_short:
 STEP
 dec rdx
 jnz forward_short
 jmp done
inverse_check:
 mov rsi,rdx
 not rsi
 cmp rsi,1
 jne long_jump
 INV shl,17
 INV shl,34
 INV shr,7
 INV shr,14
 INV shr,28
 INV shr,56
 INV shl,13
 INV shl,26
 INV shl,52
 jmp done
long_jump:
 push r8
 push r9
 push r10
 push r12
 lea r12,[rip+coeff]
 /* Count occupied forward and complement windows without optional POPCNT. */
 mov rcx,rdx
 shr rcx,32
 jz window_loop
 mov rcx,rsi
 shr rcx,32
 jz reverse
 .if SPARSE
 lea rcx,[rdx-1]
 test rcx,rdx
 jz sparse_forward
 lea rcx,[rsi-1]
 test rcx,rsi
 jz sparse_reverse
 .endif
 /* Parallel nibble occupancy count. Each low nibble sums to <=4. */
 mov r8,rdx
 mov r9,rdx
 mov rcx,rdx
 shr rcx,1
 or r8,rcx
 and r9,rcx
 mov rcx,r8
 shr rcx,2
 or r8,rcx
 mov rcx,r9
 shr rcx,2
 and r9,rcx
 mov rcx,0x1111111111111111
 and r8,rcx
 and r9,rcx
 add r8,r9
 mov rcx,r8
 shr rcx,4
 add r8,rcx
 mov rcx,0x0f0f0f0f0f0f0f0f
 and r8,rcx
 mov rcx,0x0101010101010101
 imul r8,rcx
 shr r8,56
 cmp r8,16
 jbe window_loop
reverse:
 mov rdx,rsi
 add r12,(64/WIDTH)*(1<<WIDTH)*(64/BITS)*(1<<BITS)*8
 .if SPARSE
 jmp window_loop
sparse_reverse:
 mov rdx,rsi
 add r12,524288
sparse_forward:
 bsf rcx,rdx
 and ecx,-4
 mov r10,rcx
 shl r10,13
 add r12,r10
 shr rdx,cl
 .endif
window_loop:
 mov r8d,edx
 and r8d,(1<<WIDTH)-1
 jz next_window
 shl r8,BITS+3+(5-BITS/4)
 /* log2((64/BITS)*(1<<BITS)*8): 11 for nibble,14 for byte */
 lea rsi,[r12+r8]
 xor edi,edi
 xor r9d,r9d
 .set taboff,0
 .rept 64/BITS
 mov ecx,eax
 and ecx,(1<<BITS)-1
 .if (taboff/((1<<BITS)*8))%2
 xor r9,[rsi+rcx*8+taboff]
 .else
 xor rdi,[rsi+rcx*8+taboff]
 .endif
 shr rax,BITS
 .set taboff,taboff+(1<<BITS)*8
 .endr
 mov rax,rdi
 xor rax,r9
next_window:
 add r12,(1<<WIDTH)*(64/BITS)*(1<<BITS)*8
 shr rdx,WIDTH
 jnz window_loop
 pop r12
 pop r10
 pop r9
 pop r8
done:
 push rax
 jmp finish
.balign 8,0x90
coeff:
.if WIDTH==2 && BITS==4
.incbin "map24.bin"
.elseif WIDTH==4 && BITS==4
.incbin "map44.bin"
.elseif WIDTH==2 && BITS==8
.incbin "map28.bin"
.else
.error "unsupported geometry"
.endif
finish:
