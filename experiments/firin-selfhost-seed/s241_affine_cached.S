.intel_syntax noprefix
.text
/* Owned internal gate: 0 scalar, 1 permitted, 2 probe.
   Probe requires exactly one CPU in current Linux affinity and GFNI.
   No dynamic-affinity/hotplug acceptance. */
pop rdx
pop rsi
pop rdi
push rbx
push r11
cmp edx,2
je probe
and edi,255
cmp edx,1
jne scalar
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
xor eax,eax
cpuid
cmp eax,7
jb no
mov eax,7
xor ecx,ecx
cpuid
xor eax,eax
test ecx,256
setnz al
jmp done
deny:
add rsp,128
no:
xor eax,eax
jmp done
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
pop r11
pop rbx
push rax
.balign 8,0x90
