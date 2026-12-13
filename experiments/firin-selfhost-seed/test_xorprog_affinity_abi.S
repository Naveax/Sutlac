.intel_syntax noprefix
.text
.global check169
.type check169,@function
check169:
push rbp
push rbx
push r12
push r13
push r14
push r15
mov rbp,rsp
sub rsp,544
mov dword ptr [rbp-536],0
mov qword ptr [rbp-528],0x12345678
mov qword ptr [rbp-520],0x76543210
push rdi
push rsi
push rdx
mov rbx,1192960
mov r8,1193217
mov r9,1193474
mov r10,1193731
mov r11,1193988
mov r12,1194245
mov r13,1194502
mov r14,1194759
mov r15,1195016
movdqu xmm0,[rip+sentinel0]
movdqu xmm1,[rip+sentinel1]
movdqu xmm2,[rip+sentinel2]
movdqu xmm3,[rip+sentinel3]
movdqu xmm4,[rip+sentinel4]
movdqu xmm5,[rip+sentinel5]
movdqu xmm6,[rip+sentinel6]
movdqu xmm7,[rip+sentinel7]
movdqu xmm8,[rip+sentinel8]
.incbin "s169-emitted.bin"
pop rax
lea rax,[rbp-544]
cmp rsp,rax
jne failed
cmp qword ptr [rbp-528],0x12345678
jne failed
cmp qword ptr [rbp-520],0x76543210
jne failed
cmp rbx,1192960
jne failed
cmp r8,1193217
jne failed
cmp r9,1193474
jne failed
cmp r10,1193731
jne failed
cmp r11,1193988
jne failed
cmp r12,1194245
jne failed
cmp r13,1194502
jne failed
cmp r14,1194759
jne failed
cmp r15,1195016
jne failed
pcmpeqb xmm0,[rip+sentinel0]
pmovmskb eax,xmm0
cmp eax,65535
jne failed
pcmpeqb xmm1,[rip+sentinel1]
pmovmskb eax,xmm1
cmp eax,65535
jne failed
pcmpeqb xmm2,[rip+sentinel2]
pmovmskb eax,xmm2
cmp eax,65535
jne failed
pcmpeqb xmm3,[rip+sentinel3]
pmovmskb eax,xmm3
cmp eax,65535
jne failed
pcmpeqb xmm4,[rip+sentinel4]
pmovmskb eax,xmm4
cmp eax,65535
jne failed
pcmpeqb xmm5,[rip+sentinel5]
pmovmskb eax,xmm5
cmp eax,65535
jne failed
pcmpeqb xmm6,[rip+sentinel6]
pmovmskb eax,xmm6
cmp eax,65535
jne failed
pcmpeqb xmm7,[rip+sentinel7]
pmovmskb eax,xmm7
cmp eax,65535
jne failed
pcmpeqb xmm8,[rip+sentinel8]
pmovmskb eax,xmm8
cmp eax,65535
jne failed
mov eax,1
jmp done
failed:
xor eax,eax
done:
mov rsp,rbp
pop r15
pop r14
pop r13
pop r12
pop rbx
pop rbp
ret
.section .rodata
.balign 16
sentinel0:
.byte 19,56,93,130,167,204,241,22,59,96,133,170,207,244,25,62
sentinel1:
.byte 36,73,110,147,184,221,2,39,76,113,150,187,224,5,42,79
sentinel2:
.byte 53,90,127,164,201,238,19,56,93,130,167,204,241,22,59,96
sentinel3:
.byte 70,107,144,181,218,255,36,73,110,147,184,221,2,39,76,113
sentinel4:
.byte 87,124,161,198,235,16,53,90,127,164,201,238,19,56,93,130
sentinel5:
.byte 104,141,178,215,252,33,70,107,144,181,218,255,36,73,110,147
sentinel6:
.byte 121,158,195,232,13,50,87,124,161,198,235,16,53,90,127,164
sentinel7:
.byte 138,175,212,249,30,67,104,141,178,215,252,33,70,107,144,181
sentinel8:
.byte 155,192,229,10,47,84,121,158,195,232,13,50,87,124,161,198
.section .note.GNU-stack,"",@progbits
