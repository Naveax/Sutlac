.intel_syntax noprefix
.text
.macro WRAP name
.global \name
.type \name,@function
\name:
 push rdi
 push rsi
 push rdx
 .incbin "\name\().bin"
 pop rax
 ret
.endm
WRAP w2
WRAP w4
WRAP w4u4
WRAP w4branch
.section .note.GNU-stack,"",@progbits
