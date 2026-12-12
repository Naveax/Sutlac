.intel_syntax noprefix
.text
.global check
check:
push rbp
push rbx
push r12
push r13
push r14
push r15
mov rbp,rsp
movabs rbx,0x123456789abcdef0
movabs r8,0x23456789abcdef01
movabs r9,0x3456789abcdef012
movabs r10,0x456789abcdef0123
movabs r11,0x56789abcdef01234
movabs r12,0x6789abcdef012345
movabs r13,0x789abcdef0123456
movabs r14,0x89abcdef01234567
movabs r15,0x9abcdef012345678
movdqu xmm0,[rip+sent]
movdqu xmm1,[rip+sent+16]
movdqu xmm2,[rip+sent+32]
movdqu xmm3,[rip+sent+48]
movdqu xmm4,[rip+sent+64]
push rdi
push rsi
push rdx
.incbin "s160-emitted.bin"
pop rax
cmp rsp,rbp
jne bad
.macro chk reg,val
movabs rax,\val
cmp \reg,rax
jne bad
.endm
chk rbx,0x123456789abcdef0
chk r8,0x23456789abcdef01
chk r9,0x3456789abcdef012
chk r10,0x456789abcdef0123
chk r11,0x56789abcdef01234
chk r12,0x6789abcdef012345
chk r13,0x789abcdef0123456
chk r14,0x89abcdef01234567
chk r15,0x9abcdef012345678
.macro checkx reg,offset
movdqu xmm5,[rip+sent+\offset]
pcmpeqb xmm5,\reg
pmovmskb eax,xmm5
cmp eax,65535
jne bad
.endm
checkx xmm0,0
checkx xmm1,16
checkx xmm2,32
checkx xmm3,48
checkx xmm4,64
mov eax,1
jmp endcheck
bad:
xor eax,eax
endcheck:
mov rsp,rbp
pop r15
pop r14
pop r13
pop r12
pop rbx
pop rbp
ret
.section .rodata
sent:
.quad 0x1122334455667788,0x8877665544332211,0x123456789abcdef0,0xfedcba9876543210,0xdeadbeefcafebabe,0xaabbccddeeff0011,0x0102030405060708,0x1020304050607080,0xf0e0d0c0b0a09080,0x0123456789abcdef
.section .note.GNU-stack,"",@progbits
