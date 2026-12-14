.intel_syntax noprefix
.text
.global bench_kernel
.type bench_kernel,@function
bench_kernel:
    imul rsi,rdx
    imul rcx,r8
    add rsi,rcx
    add rdx,r8
    push rdi
    push rsi
    push rdx
    .incbin "base.bin"
    pop rax
    ret
.section .note.GNU-stack,"",@progbits
