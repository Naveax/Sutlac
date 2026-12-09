/* Exact source for inline blobs; body labels bound bytes emitted by FIRIN. */
.intel_syntax noprefix
.text
.globl v122_transform_body
v122_transform_body:
    vpxor ymm0,ymm0,ymm0
    vpxor ymm1,ymm1,ymm1
    mov ecx,8
.Lloop:
    vmovq xmm2,rax
    vpbroadcastb ymm2,xmm2
    vgf2p8affineqb ymm3,ymm2,YMMWORD PTR [r11],0
    vpxor ymm0,ymm0,ymm3
    vgf2p8affineqb ymm3,ymm2,YMMWORD PTR [r11+32],0
    vpxor ymm1,ymm1,ymm3
    shr rax,8
    add r11,64
    dec ecx
    jnz .Lloop
    vmovdqu ymm4,YMMWORD PTR [r11]
    vpshufb ymm0,ymm0,ymm4
    vpshufb ymm1,ymm1,ymm4
    vextracti128 xmm2,ymm0,1
    vpslldq xmm2,xmm2,2
    vpor xmm0,xmm0,xmm2
    vextracti128 xmm2,ymm1,1
    vpslldq xmm2,xmm2,2
    vpor xmm1,xmm1,xmm2
    vmovd eax,xmm0
    vmovd ecx,xmm1
    shl rcx,32
    or rax,rcx
    vzeroupper
.globl v122_transform_end
v122_transform_end:
    ret
.globl v122_guard_body
v122_guard_body:
    push rbx
    push rdx
    xor eax,eax
    cpuid
    cmp eax,7
    jb .Labsent
    mov eax,1
    cpuid
    and ecx,0x18000002
    cmp ecx,0x18000002
    jne .Labsent
    xor ecx,ecx
    xgetbv
    and eax,6
    cmp eax,6
    jne .Labsent
    mov eax,7
    xor ecx,ecx
    cpuid
    test ebx,32
    jz .Labsent
    test ecx,256
    jz .Labsent
    mov ecx,3
    jmp .Ldone
.Labsent:
    mov ecx,1
.Ldone:
    pop rdx
    pop rbx
.globl v122_guard_end
v122_guard_end:
    ret
.section .note.GNU-stack,"",@progbits
