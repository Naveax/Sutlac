/* Fırın v1 research: typed stack IR -> direct Linux x86-64 ELF. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>

enum { SRCMAX=65536, IMAX=8192, CMAX=262144, HDR=176, VMAX=9, SMAX=64 };
enum Op { ICON, LOAD, STORE, ADD, SUB, MUL, XOR, LT, EQ, NE, JZ, JMP, READ, WRITE, EXIT };
enum Type { U64, BOOL };
typedef struct { enum Op op; uint64_t arg; size_t span; } Ins;
static unsigned char src[SRCMAX+1], code[CMAX], elf[HDR];
static char names[VMAX][64];
static Ins ir[IMAX];
static size_t len,pos,ni,n,nv,offsets[IMAX+1];
static struct { size_t at,target; } fixes[IMAX];
static size_t nf;
static int optimize=1;
static const unsigned locals[VMAX]={8,9,10,12,13,14,15,3,5};
static const unsigned scratch[]={0,1,2,6,7};
static void fail(const char *s){fprintf(stderr,"FIRIN-V1: byte %zu: %s\n",pos,s);exit(1);}
static void ws(void){while(src[pos]==' '||src[pos]=='\t'||src[pos]=='\r')pos++;}
static int alpha(unsigned c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||c=='_';}
static int digit(unsigned c){return c>='0'&&c<='9';}
static int ident(unsigned c){return alpha(c)||digit(c);}
static int take(const char *s){ws();size_t k=strlen(s);if(k>len-pos||memcmp(src+pos,s,k))return 0;pos+=k;return 1;}
static int kw(const char *s){ws();size_t k=strlen(s);if(k>len-pos||memcmp(src+pos,s,k)||ident(src[pos+k]))return 0;pos+=k;return 1;}
static int peek(const char *s){size_t old=pos;int r=kw(s);pos=old;return r;}
static void eol(void){ws();if(pos==len)return;if(src[pos++]!='\n')fail("expected end of line");}
static void blanks(void){ws();while(src[pos]=='\n'){pos++;ws();}}
static void name(char *s){ws();if(!alpha(src[pos]))fail("expected identifier");size_t k=0;while(ident(src[pos])){if(k==63)fail("identifier too long");s[k++]=(char)src[pos++];}s[k]=0;}
static int lookup(const char *s){for(size_t i=0;i<nv;i++)if(!strcmp(s,names[i]))return (int)i;return -1;}
static int reserved(const char *s){const char *k[]={"let","set","while","if","else","end","exit","write64","input64"};for(size_t i=0;i<sizeof(k)/sizeof(*k);i++)if(!strcmp(s,k[i]))return 1;return 0;}
static size_t ins(enum Op op,uint64_t a){if(ni==IMAX)fail("IR limit");ir[ni]=(Ins){op,a,pos};return ni++;}
static void expr(unsigned d);
static void atom(unsigned d){
    if(d>=SMAX)fail("expression nesting limit");
    if(take("(")){expr(d+1);if(!take(")"))fail("expected )");return;}
    ws();if(digit(src[pos])){uint64_t v=0;do{unsigned x=src[pos++]-'0';if(v>(UINT64_MAX-x)/10)fail("literal overflow");v=v*10+x;}while(digit(src[pos]));ins(ICON,v);return;}
    if(kw("input64")){ins(READ,0);return;}
    char s[64];name(s);int i=lookup(s);if(i<0)fail("unknown variable");ins(LOAD,(uint64_t)i);
}
static void product(unsigned d){atom(d);while(take("*")){atom(d);ins(MUL,0);}}
static void sum(unsigned d){product(d);for(;;){if(take("+")){product(d);ins(ADD,0);}else if(take("-")){product(d);ins(SUB,0);}else return;}}
static void xors(unsigned d){sum(d);while(take("^")){sum(d);ins(XOR,0);}}
static void expr(unsigned d){xors(d);enum Op op;if(take("=="))op=EQ;else if(take("!="))op=NE;else if(take("<"))op=LT;else return;xors(d);ins(op,0);}
static void block(unsigned depth){
    if(depth>=SMAX)fail("block nesting limit");
    for(;;){blanks();if(pos==len||peek("end")||peek("else")||peek("exit"))return;
        if(kw("set")){char s[64];name(s);int i=lookup(s);if(i<0)fail("unknown variable");if(!take("="))fail("expected =");expr(0);ins(STORE,(uint64_t)i);eol();}
        else if(kw("write64")){expr(0);ins(WRITE,0);eol();}
        else if(kw("while")){size_t start=ni;expr(0);size_t j=ins(JZ,0);eol();block(depth+1);if(!kw("end"))fail("expected end");eol();ins(JMP,start);ir[j].arg=ni;}
        else if(kw("if")){expr(0);size_t j=ins(JZ,0);eol();block(depth+1);if(kw("else")){eol();size_t end=ins(JMP,0);ir[j].arg=ni;block(depth+1);ir[end].arg=ni;}else ir[j].arg=ni;if(!kw("end"))fail("expected end");eol();}
        else fail("expected statement (let only in declaration prefix)");
    }
}
static void parse(void){
    blanks();while(kw("let")){char s[64];name(s);if(reserved(s)||lookup(s)>=0||nv==VMAX)fail("reserved, duplicate or too many variables");if(!take("="))fail("expected =");expr(0);ins(STORE,nv);strcpy(names[nv++],s);eol();blanks();}
    block(0);if(!kw("exit"))fail("expected final exit");expr(0);ins(EXIT,0);eol();blanks();if(pos!=len)fail("trailing input");
}
/* The parser emits a linear typed stack IR. All branch targets must have an
 * empty expression stack. No declaration is permitted inside a branch. */
static void verify(void){enum Type st[SMAX];size_t d=0;unsigned init=0;unsigned char boundary[IMAX]={0};
    for(size_t i=0;i<ni;i++){Ins x=ir[i];pos=x.span;boundary[i]=(d==0);
        switch(x.op){
        case ICON:case READ:case LOAD:
            if(x.op==LOAD&&(x.arg>=nv||!(init&(1u<<x.arg))))fail("uninitialized load");
            if(d==SMAX)fail("IR stack limit");
            st[d++]=U64;break;
        case ADD:case SUB:case MUL:case XOR:case LT:case EQ:case NE:
            if(d<2||st[d-1]!=U64||st[d-2]!=U64)fail("binary operation requires u64 operands");
            --d;st[d-1]=x.op>=LT?BOOL:U64;break;
        case STORE:case WRITE:case EXIT:
            if(d!=1||st[0]!=U64)fail("statement requires one u64");
            d=0;if(x.op==STORE){if(x.arg>=nv)fail("bad local");init|=1u<<x.arg;}if(x.op==EXIT&&i+1!=ni)fail("early exit");break;
        case JZ:if(d!=1||st[0]!=BOOL)fail("condition requires bool comparison");d=0;break;
        case JMP:if(d)fail("nonempty jump stack");break;
        default:fail("unknown IR operation");
        }
    }
    if(d||!ni||ir[ni-1].op!=EXIT)fail("invalid IR termination");
    for(size_t i=0;i<ni;i++)if(ir[i].op==JZ||ir[i].op==JMP){if(ir[i].arg>=ni||!boundary[ir[i].arg])fail("invalid branch target");}
}
static void emit(unsigned v){if(n==CMAX)fail("code limit");code[n++]=(unsigned char)v;}
static void le(unsigned char *p,uint64_t v,size_t k){for(size_t i=0;i<k;i++){p[i]=(unsigned char)v;v>>=8;}}
static void imm(uint64_t v,size_t k){for(size_t i=0;i<k;i++){emit((unsigned)v);v>>=8;}}
#define OP(...) do{const unsigned char b[]={__VA_ARGS__};for(size_t z=0;z<sizeof(b);z++)emit(b[z]);}while(0)
static void rex(unsigned r,unsigned b){emit(0x48|((r>>3)<<2)|(b>>3));}
static void rr(unsigned op,unsigned dst,unsigned src_reg){rex(src_reg,dst);emit(op);emit(0xc0|((src_reg&7)<<3)|(dst&7));}
static void mov(unsigned dst,unsigned r){if(dst!=r)rr(0x89,dst,r);}
static void constant(unsigned r,uint64_t v){if(v<=UINT32_MAX){if(r>=8)emit(0x41);emit(0xb8|(r&7));imm(v,4);}else{rex(0,r);emit(0xb8|(r&7));imm(v,8);}}
/* The bounded expression stack uses five registers, then fixed slots at rsp.
 * r11 is scratch only; syscalls clobber rcx/r11, so READ saves all live temps. */
static void stackmem(unsigned opcode,unsigned r,size_t disp){rex(r,4);emit(opcode);emit(0x84|((r&7)<<3));emit(0x24);imm(disp,4);}
static void put(size_t d,unsigned r){if(d<5)mov(scratch[d],r);else stackmem(0x89,r,(d-5)*8);}
static unsigned get(size_t d,unsigned temp){if(d<5)return scratch[d];stackmem(0x8b,temp,(d-5)*8);return temp;}
static void jump(unsigned condition,size_t target){if(condition){emit(0x0f);emit(condition);}else emit(0xe9);fixes[nf].at=n;fixes[nf++].target=target;imm(0,4);}
static void syscall_io(unsigned writing,size_t d){
    /* Save live scratch registers in a disjoint reserved region. */
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x89,scratch[i],480+i*8);
    constant(0,writing?1:0);constant(7,writing?1:0);OP(0x48,0x8d,0xb4,0x24);imm(520,4);constant(2,8);OP(0x0f,0x05);
    OP(0x48,0x83,0xf8,8,0x74,12);constant(0,60);constant(7,74);OP(0x0f,0x05);
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x8b,scratch[i],480+i*8);
}
/* If-convert a bounded pure assignment diamond. No read, write, division,
 * trapping arithmetic or other side effect is allowed in either arm. */
static int leaf(Ins x){return x.op==LOAD||x.op==ICON;}
static int pure(Ins x){return x.op==ADD||x.op==SUB||x.op==MUL||x.op==XOR;}
static void leaf_reg(Ins x,unsigned r){if(x.op==LOAD)mov(r,locals[x.arg]);else constant(r,x.arg);}
static void pure_reg(Ins x,unsigned l,unsigned r){if(x.op==MUL){rex(l,r);OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}else rr(x.op==ADD?0x01:x.op==SUB?0x29:0x31,l,r);}
static int diamond(size_t i){
    if(i+13>=ni||!leaf(ir[i])||!leaf(ir[i+1])||ir[i+2].op<LT||ir[i+2].op>NE||ir[i+3].op!=JZ||ir[i+3].arg!=i+9||!leaf(ir[i+4])||!leaf(ir[i+5])||!pure(ir[i+6])||ir[i+7].op!=STORE||ir[i+8].op!=JMP||ir[i+8].arg!=i+13||!leaf(ir[i+9])||!leaf(ir[i+10])||!pure(ir[i+11])||ir[i+12].op!=STORE||ir[i+7].arg!=ir[i+12].arg)return 0;
    for(size_t k=0;k<ni;k++)if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>i&&ir[k].arg<i+13&&k!=i+3)return 0;
    leaf_reg(ir[i+4],0);leaf_reg(ir[i+5],1);pure_reg(ir[i+6],0,1);
    leaf_reg(ir[i+9],2);leaf_reg(ir[i+10],1);pure_reg(ir[i+11],2,1);
    leaf_reg(ir[i],6);leaf_reg(ir[i+1],7);rr(0x39,6,7);
    /* select false result in rdx when condition is false */
    rex(0,2);OP(0x0f);emit(ir[i+2].op==LT?0x43:ir[i+2].op==EQ?0x45:0x44);emit(0xc2);
    mov(locals[ir[i+7].arg],0);return 1;
}
static void generate(void){size_t d=0;OP(0x48,0x81,0xec);imm(528,4); /* reserved spill and syscall area */
    for(size_t i=0;i<ni;i++){Ins x=ir[i];offsets[i]=n;pos=x.span;unsigned r,l;
        /* Peepholes on verified straight-line sequences only. Interior IR
         * indices have nonempty stacks, so the verifier forbids jumps there. */
        if(optimize && d==0 && diamond(i)){i+=12;continue;}
        if(optimize && d==0 && i+3<ni && x.op==LOAD && ir[i+1].op==ICON && ir[i+1].arg<=INT32_MAX && ir[i+3].op==STORE && ir[i+3].arg==x.arg){
            enum Op op=ir[i+2].op;
            if(op==ADD||op==SUB||op==XOR){unsigned reg=locals[x.arg],ext=op==ADD?0:op==SUB?5:6;rex(0,reg);emit(0x81);emit(0xc0|(ext<<3)|(reg&7));imm(ir[i+1].arg,4);i+=3;continue;}
        }
        if(optimize && d==0 && i+3<ni && x.op==LOAD && (ir[i+1].op==LOAD||(ir[i+1].op==ICON&&ir[i+1].arg<=INT32_MAX)) && ir[i+3].op==JZ){
            enum Op op=ir[i+2].op;
            if(op==LT||op==EQ||op==NE){unsigned reg=locals[x.arg];if(ir[i+1].op==LOAD)rr(0x39,reg,locals[ir[i+1].arg]);else{rex(0,reg);emit(0x81);emit(0xf8|(reg&7));imm(ir[i+1].arg,4);}jump(op==LT?0x83:op==EQ?0x85:0x84,ir[i+3].arg);i+=3;continue;}
        }
        switch(x.op){
        case ICON:if(d<5)constant(scratch[d],x.arg);else{constant(11,x.arg);put(d,11);}d++;break;
        case LOAD:put(d++,locals[x.arg]);break;
        case STORE:mov(locals[x.arg],get(--d,11));break;
        case ADD:case SUB:case XOR:case MUL:case LT:case EQ:case NE:
            r=get(--d,11);int spilled=d-1>=5;
            if(spilled){stackmem(0x89,0,472);l=get(d-1,0);}else l=scratch[d-1];
            if(x.op==MUL){rex(l,r);OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}
            else if(x.op==ADD||x.op==SUB||x.op==XOR)rr(x.op==ADD?0x01:x.op==SUB?0x29:0x31,l,r);
            else {rr(0x39,l,r);emit(0x40|(l>>3));OP(0x0f);emit(x.op==LT?0x92:x.op==EQ?0x94:0x95);emit(0xc0|(l&7));rex(l,l);OP(0x0f,0xb6);emit(0xc0|((l&7)<<3)|(l&7));}
            if(spilled){put(d-1,l);stackmem(0x8b,0,472);}
            break;
        case JZ:r=get(--d,11);rr(0x85,r,r);jump(0x84,x.arg);break;
        case JMP:jump(0,x.arg);break;
        case READ:syscall_io(0,d);stackmem(0x8b,11,520);put(d++,11);break;
        case WRITE:r=get(--d,11);stackmem(0x89,r,520);syscall_io(1,d);break;
        case EXIT:mov(7,get(--d,11));constant(0,60);OP(0x0f,0x05);break;
        }
    }
    offsets[ni]=n;for(size_t i=0;i<nf;i++){size_t at=fixes[i].at;int64_t delta=(int64_t)offsets[fixes[i].target]-(int64_t)(at+4);le(code+at,(uint32_t)delta,4);}
}
static void header(void){uint64_t base=0x400000,size=HDR+n;memcpy(elf,"\177ELF",4);elf[4]=2;elf[5]=1;elf[6]=1;le(elf+16,2,2);le(elf+18,62,2);le(elf+20,1,4);le(elf+24,base+HDR,8);le(elf+32,64,8);le(elf+52,64,2);le(elf+54,56,2);le(elf+56,2,2);
    le(elf+64,1,4);le(elf+68,5,4);le(elf+80,base,8);le(elf+88,base,8);le(elf+96,size,8);le(elf+104,size,8);le(elf+112,4096,8);
    le(elf+120,0x6474e551,4);le(elf+124,6,4);le(elf+168,16,8); /* PT_GNU_STACK RW, not executable */
}
int main(int argc,char **argv){if((argc!=4&&argc!=5)||strcmp(argv[2],"-o")||(argc==5&&strcmp(argv[4],"--no-opt"))){fprintf(stderr,"usage: firin-v1 INPUT.stc -o OUTPUT [--no-opt]\n");return 1;}
    if(argc==5)optimize=0;
    FILE *in=fopen(argv[1],"rb");if(!in)fail("cannot open input");len=fread(src,1,sizeof(src),in);if(ferror(in)||len>SRCMAX){fclose(in);fail("input limit or read error");}fclose(in);if(memchr(src,0,len))fail("NUL source");parse();verify();generate();header();
    int fd=open(argv[3],O_WRONLY|O_CREAT|O_EXCL,0700);if(fd<0)fail("cannot create new output");FILE *out=fdopen(fd,"wb");if(!out){close(fd);unlink(argv[3]);fail("output stream");}int ok=fwrite(elf,1,HDR,out)==HDR&&fwrite(code,1,n,out)==n;if(fclose(out))ok=0;if(!ok){unlink(argv[3]);fail("output write");}return 0;
}
