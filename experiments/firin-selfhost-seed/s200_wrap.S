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
WRAP tab24
WRAP tab44
WRAP tab28
.section .note.GNU-stack,"",@progbits
