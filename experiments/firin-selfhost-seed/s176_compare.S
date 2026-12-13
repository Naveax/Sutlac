.intel_syntax noprefix
.text
.macro WRAP name
.global \name
.type \name,@function
\name:
 push rbp
 mov rbp,rsp
 sub rsp,544
 mov dword ptr [rbp-536],ecx
 push rdi
 push rsi
 push rdx
 .incbin "\name\().bin"
 pop rax
 leave
 ret
.endm
WRAP s175
WRAP shift
WRAP reduce
WRAP both
.section .note.GNU-stack,"",@progbits
