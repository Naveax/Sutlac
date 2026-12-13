/* Test-only, x86-64 SysV. Return bit 0=AVX2, bit 1=AVX512F. */
.intel_syntax noprefix
.text
.global s170_isa_detect
.type s170_isa_detect,@function
s170_isa_detect:
    push rbx
    xor eax,eax
    xor ecx,ecx
    cpuid
    cmp eax,7
    jb .Lnone
    mov eax,1
    xor ecx,ecx
    cpuid
    and ecx,0x1c000000
    cmp ecx,0x1c000000
    jne .Lnone
    xor ecx,ecx
    xgetbv
    mov r8d,eax
    and eax,6
    cmp eax,6
    jne .Lnone
    mov eax,7
    xor ecx,ecx
    cpuid
    xor eax,eax
    bt ebx,5
    setc al
    and r8d,0xe6
    cmp r8d,0xe6
    jne .Ldone
    bt ebx,16
    setc dl
    movzx edx,dl
    lea eax,[rax+rdx*2]
.Ldone:
    pop rbx
    ret
.Lnone:
    xor eax,eax
    jmp .Ldone
.size s170_isa_detect,.-s170_isa_detect
.section .note.GNU-stack,"",@progbits
