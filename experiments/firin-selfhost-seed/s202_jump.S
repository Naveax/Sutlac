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
 /* Cheap single occupied bit bypasses the direction scan. */
 lea rcx,[rdx-1]
 test rcx,rdx
 jz window_loop
 lea rcx,[rsi-1]
 test rcx,rsi
 jz reverse
 /* Count occupied forward and complement windows without optional POPCNT. */
 mov rcx,rdx
 shr rcx,32
 jz window_loop
 mov rcx,rsi
 shr rcx,32
 jz reverse
 mov r8,rdx
 xor r9d,r9d
 mov r10d,(64+WIDTH-1)/WIDTH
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
 add r12,((64+WIDTH-1)/WIDTH)*((1<<WIDTH)-COMPACT)*2048
window_loop:
 .if SKIP
 bsf rcx,rdx
 .if WIDTH==4
 and ecx,-4
 mov r10,rcx
 shl r10,13
 .else
 imul ecx,ecx,43
 shr ecx,7
 imul r10,rcx,14336
 lea ecx,[rcx+rcx*2]
 .endif
 add r12,r10
 shr rdx,cl
 .endif
 mov r8d,edx
 and r8d,(1<<WIDTH)-1
 jz next_window
 sub r8,COMPACT
 shl r8,11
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
 add r12,((1<<WIDTH)-COMPACT)*2048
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
.if WIDTH==3 && COMPACT==1
.incbin "map34c.bin"
.elseif WIDTH==4 && COMPACT==0
.incbin "map44.bin"
.else
.error "unsupported geometry"
.endif
finish:
