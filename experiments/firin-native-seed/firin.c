/* Experimental SUTLAC native seed: Linux x86-64, no external backend. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>

enum { LIMIT = 65536, HEADER = 120 };
static unsigned char src[LIMIT+1], code[LIMIT], elf[HEADER];
static size_t pos, len, n;
static void fail(const char *msg) {
    fprintf(stderr, "FIRIN-SEED: byte %zu: %s\n", pos, msg);
    exit(1);
}
static void emit(unsigned v) { if (n == LIMIT) fail("code limit"); code[n++] = (unsigned char)v; }
static void bytes(const unsigned char *p, size_t k) { for (size_t i=0;i<k;i++) emit(p[i]); }
#define OP(...) bytes((const unsigned char[]){__VA_ARGS__}, sizeof((const unsigned char[]){__VA_ARGS__}))
static void le(unsigned char *p, uint64_t v, size_t k) { for(size_t i=0;i<k;i++){p[i]=(unsigned char)v;v>>=8;} }
static void imm(uint64_t v, size_t k) { for(size_t i=0;i<k;i++){emit((unsigned)v);v>>=8;} }
static void ws(void) { while(src[pos]==' ' || src[pos]=='\t' || src[pos]=='\r') pos++; }
static int take(unsigned c) { ws(); if(src[pos]==c){pos++;return 1;}return 0; }
static int word(const char *w) { ws(); size_t k=strlen(w); if(k>len-pos || memcmp(src+pos,w,k)) return 0; if(src[pos+k]!=' ' && src[pos+k]!='\t') return 0; pos+=k;return 1; }
static void line(void) { ws(); if(pos==len)return; if(src[pos++]!='\n')fail("expected end of line"); }
static void expr(unsigned depth);
static void atom(unsigned depth) {
    if(depth>64)fail("expression nesting limit");
    if(take('(')){expr(depth+1);if(!take(')'))fail("expected )");return;}
    ws(); if(src[pos]<'0'||src[pos]>'9')fail("expected unsigned integer");
    uint64_t v=0;
    do { unsigned d=src[pos++]-'0';if(v>(UINT64_MAX-d)/10)fail("integer literal overflow");v=v*10+d; } while(src[pos]>='0'&&src[pos]<='9');
    OP(0x48,0xb8);imm(v,8); /* mov rax, imm64 */
}
static void product(unsigned depth) {
    atom(depth);while(take('*')){emit(0x50);atom(depth);emit(0x59);OP(0x48,0x0f,0xaf,0xc1);} /* push/pop, imul */
}
static void expr(unsigned depth) {
    product(depth);for(;;){int add=take('+');if(!add&&!take('-'))return;emit(0x50);product(depth);emit(0x59);
        if(add)OP(0x48,0x01,0xc8);else OP(0x48,0x29,0xc1,0x48,0x89,0xc8);}
}
static void print_literal(void) {
    unsigned char text[LIMIT];size_t k=0;
    if(!take('"'))fail("expected string literal");
    while(pos<len && src[pos]!='"'){
        unsigned c=src[pos++];if(c=='\\'){if(pos==len)fail("unfinished escape");c=src[pos++];if(c=='n')c='\n';else if(c=='t')c='\t';else if(c!='\\'&&c!='"')fail("unsupported escape");}
        else if(c<32 || c>126)fail("seed strings require printable ASCII");
        text[k++]=(unsigned char)c;
    }
    if(!take('"'))fail("unterminated string");
    /* write(1, RIP-relative literal, k); exit(74) on short/error write. */
    OP(0xb8,1,0,0,0,0xbf,1,0,0,0,0x48,0x8d,0x35);imm(32,4);
    emit(0xba);imm(k,4);OP(0x0f,0x05,0x48,0x3d);imm(k,4);
    OP(0x74,12,0xb8,60,0,0,0,0xbf,74,0,0,0,0x0f,0x05);
    emit(0xe9);imm(k,4);bytes(text,k);
}
static void parse(void) {
    for(;;){ws();if(src[pos]=='\n'){pos++;continue;}if(!word("print"))break;print_literal();line();}
    if(!word("exit"))fail("expected final exit expression");
    expr(0);line();ws();while(src[pos]=='\n'){pos++;ws();}if(pos!=len)fail("unexpected trailing input");
    OP(0x48,0x89,0xc7,0xb8,60,0,0,0,0x0f,0x05); /* exit(rax) */
}
static void header(void) {
    const uint64_t base=0x400000, size=HEADER+n;
    memcpy(elf,"\177ELF",4);elf[4]=2;elf[5]=1;elf[6]=1;
    le(elf+16,2,2);le(elf+18,62,2);le(elf+20,1,4);le(elf+24,base+HEADER,8);le(elf+32,64,8);
    le(elf+52,64,2);le(elf+54,56,2);le(elf+56,1,2);
    le(elf+64,1,4);le(elf+68,5,4);le(elf+80,base,8);le(elf+88,base,8);
    le(elf+96,size,8);le(elf+104,size,8);le(elf+112,4096,8);
}
int main(int argc,char **argv) {
    if(argc!=4||strcmp(argv[2],"-o")){fprintf(stderr,"usage: firin-seed INPUT.stc -o OUTPUT\n");return 1;}
    FILE *in=fopen(argv[1],"rb");if(!in)fail("cannot open input");len=fread(src,1,sizeof(src),in);if(ferror(in)||len>LIMIT){fclose(in);fail("input too large or unreadable");}fclose(in);
    if(memchr(src,0,len))fail("NUL in source");
    parse();header();
    int fd=open(argv[3],O_WRONLY|O_CREAT|O_EXCL,0700);if(fd<0)fail("cannot create new output (existing files are preserved)");
    FILE *out=fdopen(fd,"wb");if(!out){close(fd);unlink(argv[3]);fail("cannot open output stream");}
    int ok=fwrite(elf,1,HEADER,out)==HEADER && fwrite(code,1,n,out)==n;
    if(fclose(out)!=0)ok=0;
    if(!ok){unlink(argv[3]);fail("output write failed");}return 0;
}
