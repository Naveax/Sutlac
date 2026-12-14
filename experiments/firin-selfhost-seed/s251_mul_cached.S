.intel_syntax noprefix
.text
/* Stack: a,b -> polynomial product modulo X^64 + P. */
pop rdx
pop rsi
pop rdi
push rbx
push r8
push r9
push r10
push r11
cmp edx,2
je probe
cmp edx,1
jne scalar
.if PER_CALL
mov eax,1
cpuid
test ecx,2
jz scalar
.endif
sub rsp,32
movdqu [rsp],xmm0
movdqu [rsp+16],xmm1
movq xmm0,rdi
movq xmm1,rsi
pclmulqdq xmm0,xmm1,0
movq r8,xmm0
psrldq xmm0,8
movq r9,xmm0
mov r10,r8
shr r10,63
lea rcx,[r9+r9]
or r10,rcx
movq xmm0,r10
mov rcx,0x13fd0cd417496dc
movq xmm1,rcx
pclmulqdq xmm0,xmm1,0
psrldq xmm0,8
movq r11,xmm0
xor r11,r10
shr r11,1
movq xmm0,r11
mov rcx,0x13ed4a358913201
movq xmm1,rcx
pclmulqdq xmm0,xmm1,0
movq rax,xmm0
psrldq xmm0,8
movq rdx,xmm0
xor rdx,r9
xor rdx,r11
and edx,1
neg rdx
and rdx,rcx
xor rax,r8
xor rax,rdx
movdqu xmm0,[rsp]
movdqu xmm1,[rsp+16]
add rsp,32
jmp done
probe:
sub rsp,128
mov eax,204
xor edi,edi
mov esi,128
mov rdx,rsp
syscall
test rax,rax
jle deny
cmp rax,128
ja deny
test al,7
jnz deny
xor ecx,ecx
xor edi,edi
scan:
mov rdx,[rsp+rcx]
test rdx,rdx
jz next
test edi,edi
jnz deny
lea rsi,[rdx-1]
test rsi,rdx
jnz deny
mov edi,1
next:
add ecx,8
cmp rcx,rax
jb scan
test edi,edi
jz deny
add rsp,128
mov eax,1
cpuid
xor eax,eax
test ecx,2
setnz al
jmp done
deny:
add rsp,128
no:
xor eax,eax
jmp done
scalar:
xor eax,eax
mov rcx,0x13ed4a358913201
test rsi,rsi
jz done
loop_scalar:
shr rsi,1
sbb rdx,rdx
and rdx,rdi
xor rax,rdx
shl rdi,1
sbb rdx,rdx
and rdx,rcx
xor rdi,rdx
test rsi,rsi
jnz loop_scalar
done:
pop r11
pop r10
pop r9
pop r8
pop rbx
push rax
.balign 8,0x90
