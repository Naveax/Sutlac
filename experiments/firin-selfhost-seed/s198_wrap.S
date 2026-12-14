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
WRAP base
WRAP split
WRAP leaf
WRAP filter
WRAP fast
WRAP unit
.section .note.GNU-stack,"",@progbits
