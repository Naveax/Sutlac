.intel_syntax noprefix
.text
.global auto_pair,scalar_pair,end_blocks
.macro pair name, auto
\name:
.if \auto
 test ebx,ebx
 jz .Lscalar\@
 pop rcx
 pop rax
 movq xmm0,rax
 movq xmm1,rcx
 pclmulqdq xmm0,xmm1,0
 movq rax,xmm0
 psrldq xmm0,8
 movq rcx,xmm0
 push rax
 push rcx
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
 push r8
 push r9
.Ldone\@:
 .balign 8,0x90
.endm
pair auto_pair,1
pair scalar_pair,0
end_blocks:
.section .note.GNU-stack,"",@progbits
