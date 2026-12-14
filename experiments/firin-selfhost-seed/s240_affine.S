.intel_syntax noprefix
.text
/* Experimental stack opcode: byte, affine matrix word, reserved -> byte.
   Hardware path uses legacy GFNI and checks actual CPUID before execution.
   GPR homes and XMM0/1 preserved. */
pop rdx
pop rsi
pop rdi
push rbx
and edi,255
.if GUARDED
xor eax,eax
cpuid
cmp eax,7
jb scalar
mov eax,7
xor ecx,ecx
cpuid
test ecx,256
jz scalar
sub rsp,32
movdqu [rsp],xmm0
movdqu [rsp+16],xmm1
mov rax,0x0101010101010101
imul rax,rdi
movq xmm0,rax
movq xmm1,rsi
gf2p8affineqb xmm0,xmm1,0
movq rax,xmm0
and eax,255
movdqu xmm0,[rsp]
movdqu xmm1,[rsp+16]
add rsp,32
jmp done
.endif
scalar:
mov rax,0x0101010101010101
imul rax,rdi
and rax,rsi
mov rcx,rax
shr rcx,4
xor rax,rcx
mov rcx,rax
shr rcx,2
xor rax,rcx
mov rcx,rax
shr rcx,1
xor rax,rcx
mov rcx,0x0101010101010101
and rax,rcx
mov rcx,0x8040201008040201
imul rax,rcx
shr rax,56
done:
pop rbx
push rax
.balign 8,0x90
