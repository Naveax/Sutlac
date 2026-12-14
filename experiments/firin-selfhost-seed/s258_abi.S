.intel_syntax noprefix
.text
.global probe
.type probe,@function
probe:
push rbx
push rbp
push r12
push r13
push r14
push r15
push rcx
mov rax,0x258abc1234567890
push rax
push rdi
push rsi
push rdx
mov ebx,0x125801
mov ebp,0x125802
mov r8d,0x125803
mov r9d,0x125804
mov r10d,0x125805
mov r11d,0x125806
mov r12d,0x125807
mov r13d,0x125808
mov r14d,0x125809
mov r15d,0x12580a
.incbin "opcode.bin"
pop rax
xor edx,edx
.macro check reg,num,bit
cmp \reg,\num
je 1f
or edx,\bit
1:
.endm
check rbx,0x125801,1
check rbp,0x125802,2
check r8,0x125803,4
check r9,0x125804,8
check r10,0x125805,16
check r11,0x125806,32
check r12,0x125807,64
check r13,0x125808,128
check r14,0x125809,256
check r15,0x12580a,512
pop rsi
mov rcx,0x258abc1234567890
cmp rsi,rcx
je 2f
or edx,1024
2:
pop rcx
mov [rcx],rax
mov eax,edx
pop r15
pop r14
pop r13
pop r12
pop rbp
pop rbx
ret
.size probe,.-probe
.section .note.GNU-stack,"",@progbits
