.intel_syntax noprefix
.text
.global init, auto_gfni, scalar_gfni, end_blocks
init:
 mov eax,1
 cpuid
 mov r8d,ecx
 and r8d,2
 xor eax,eax
 cpuid
 cmp eax,7
 jb .Lno7
 mov eax,7
 xor ecx,ecx
 cpuid
 and ecx,256
 jmp .Lsave
.Lno7:
 xor ecx,ecx
.Lsave:
 shl rcx,32
 or rcx,r8
 mov rbx,rcx
 .balign 8,0x90
.macro affine name, auto
\name:
.if \auto
 bt rbx,40
 jnc .Lscalar\@
 pop rcx
 pop rax
 movq xmm0,rax
 movq xmm1,rcx
 gf2p8affineqb xmm0,xmm1,0
 movq rax,xmm0
 push rax
 jmp .Ldone\@
.endif
.Lscalar\@:
 pop rcx
 pop rax
 xor edx,edx
 mov r11d,8
.Louter\@:
 xor r9d,r9d
 mov r8d,8
.Linner\@:
 mov r10b,al
 and r10b,cl
 setpo r10b
 shl r9d,1
 or r9b,r10b
 ror rcx,8
 dec r8d
 jnz .Linner\@
 or rdx,r9
 ror rdx,8
 shr rax,8
 dec r11d
 jnz .Louter\@
 push rdx
.Ldone\@:
 .balign 8,0x90
.endm
affine auto_gfni,1
affine scalar_gfni,0
end_blocks:
.section .note.GNU-stack,"",@progbits
