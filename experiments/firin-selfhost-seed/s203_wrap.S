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
WRAP tab44
WRAP skip44
WRAP compact34
WRAP skip34
WRAP swar44
WRAP guard44
.section .note.GNU-stack,"",@progbits
