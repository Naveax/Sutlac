.intel_syntax noprefix
.text
# Reference encoding only; not linked into the self-hosted compiler.
# Input stack: lhs, rhs. Output stack: selected u64 half of GF(2) product.
# Clobbers caller-scratch rax,rcx,rdx,r8,r9,xmm0,xmm1 and flags.
.global auto_lo, auto_hi, scalar_lo, scalar_hi
.macro block name, high, auto
\name:
.if \auto
 push rbx
 mov eax,1
 cpuid
 pop rbx
 test ecx,2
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
.if \auto
.if \high
 .byte 0x0f,0x1f,0x80,0,0,0,0
.else
 .byte 0x0f,0x1f,0x40,0
.endif
.else
 .byte 0x0f,0x1f,0x80,0,0,0,0
.endif
.endm
block auto_lo,0,1
block auto_hi,1,1
block scalar_lo,0,0
block scalar_hi,1,0
.global end_blocks
end_blocks:
.section .note.GNU-stack,"",@progbits
