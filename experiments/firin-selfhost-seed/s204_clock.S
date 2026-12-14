.intel_syntax noprefix
.text
.global _start
_start:
 sub rsp,64
 xor r8d,r8d
read_word:
 xor eax,eax
 xor edi,edi
 lea rsi,[rsp+r8]
 mov edx,8
 syscall
 cmp rax,8
 jne bad_io
 add r8,8
 cmp r8,24
 jb read_word
 .if CLOCK
 mov eax,228
 mov edi,4
 lea rsi,[rsp+40]
 syscall
 test rax,rax
 jne bad_clock
 imul rax,[rsp+40],1000000000
 add rax,[rsp+48]
 mov [rsp+32],rax
 .endif
 push qword ptr [rsp]
 push qword ptr [rsp+16]
 push qword ptr [rsp+32]
 .incbin "selected.bin"
 pop rax
 mov [rsp+24],rax
 .if CLOCK
 mov eax,228
 mov edi,4
 lea rsi,[rsp+40]
 syscall
 test rax,rax
 jne bad_clock
 imul rax,[rsp+40],1000000000
 add rax,[rsp+48]
 sub rax,[rsp+32]
 mov [rsp+32],rax
 .endif
 mov eax,1
 mov edi,1
 lea rsi,[rsp+24]
 mov edx,8+8*CLOCK
 syscall
 cmp rax,8+8*CLOCK
 jne bad_io
 xor edi,edi
 jmp terminate
bad_io:
 mov edi,74
 jmp terminate
bad_clock:
 mov edi,77
terminate:
 mov eax,60
 syscall
.section .note.GNU-stack,"",@progbits
