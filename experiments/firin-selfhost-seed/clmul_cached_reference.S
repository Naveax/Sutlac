.intel_syntax noprefix
.text
.global init,auto_lo,auto_hi,scalar_lo,scalar_hi,end_blocks
init:
 mov eax,1
 cpuid
 and ecx,2
 mov ebx,ecx
 .balign 16,0x90
.macro block name, high, auto
\name:
.if \auto
 test ebx,ebx
 jz .Lscalar\@
 pop rcx
 pop rax
 movq xmm0,rax
 movq xmm1,rcx
 pclmulqdq xmm0,xmm1,0
.if \high
 psrldq xmm0,8
.endif
 movq rax,xmm0
 push rax
 jmp .Ldone\@
.endif
.Lscalar\@:
 pop rcx
 pop rax
 xor edx,edx
 xor r8d,r8d
 xor r9d,r9d
.Lloop\@:
 test rcx,rcx
 jz .Lfinish\@
 test cl,1
 jz .Lskip\@
 xor r8,rax
 xor r9,rdx
.Lskip\@:
 shld rdx,rax,1
 shl rax,1
 shr rcx,1
 jmp .Lloop\@
.Lfinish\@:
.if \high
 push r9
.else
 push r8
.endif
.Ldone\@:
 .balign 8,0x90
.endm
block auto_lo,0,1
block auto_hi,1,1
block scalar_lo,0,0
block scalar_hi,1,0
end_blocks:
.section .note.GNU-stack,"",@progbits
