/* Fırın v31 research: typed stack IR -> direct Linux x86-64 ELF. */
#include <stdint.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include "../firin-native-v88/cpu_key.h"
#include "../firin-bootstrap-b01/source_buffer.h"
#include "../firin-bootstrap-b01/checked_buffer.h"
#if defined(__i386__) || defined(__x86_64__)
#include <cpuid.h>
#endif

/* B01.5 experimental bootstrap capacity. Preserve the historical default
 * and all independent benchmark policy. This is not an unbounded IR. */
#ifndef FIRIN_IR_LIMIT
#define FIRIN_IR_LIMIT 8192
#endif
#if FIRIN_IR_LIMIT < 8192 || FIRIN_IR_LIMIT > 32768
#error "FIRIN_IR_LIMIT must be in 8192..32768"
#endif
/* B01.6: keep default function policy and opt in to larger modules. */
#ifndef FIRIN_FUNCTION_LIMIT
#define FIRIN_FUNCTION_LIMIT 16
#endif
#if FIRIN_FUNCTION_LIMIT < 16 || FIRIN_FUNCTION_LIMIT > 64
#error "FIRIN_FUNCTION_LIMIT must be in 16..64"
#endif
#ifndef FIRIN_ARRAY_LIMIT
#define FIRIN_ARRAY_LIMIT 4
#endif
#if FIRIN_ARRAY_LIMIT < 4 || FIRIN_ARRAY_LIMIT > 16
#error "FIRIN_ARRAY_LIMIT must be in 4..16"
#endif
#ifndef FIRIN_LOCAL_LIMIT
#define FIRIN_LOCAL_LIMIT 9
#endif
#if FIRIN_LOCAL_LIMIT < 9 || FIRIN_LOCAL_LIMIT > 31
#error "FIRIN_LOCAL_LIMIT must be in 9..31"
#endif
/* B01.6e: expanded private argument ABI is confined to the wide backend.
 * Expression spills [0,472), emergency spill at 472, scratch save
 * [480,520), I/O at 520, outgoing arguments [528,FRAME).
 * Legacy register/optimizer frames retain exactly the four-argument layout. */
/* Experimental borrowed file descriptors. No new legacy optimizer effects. */
#ifndef FIRIN_BORROWED_FD
#define FIRIN_BORROWED_FD 0
#endif
#if FIRIN_BORROWED_FD != 0 && FIRIN_BORROWED_FD != 1
#error "FIRIN_BORROWED_FD must be 0 or 1"
#endif
#if FIRIN_BORROWED_FD && FIRIN_LOCAL_LIMIT <= 9
#error "borrowed fd requires wide backend"
#endif
#ifndef FIRIN_ARGUMENT_LIMIT
#define FIRIN_ARGUMENT_LIMIT 4
#endif
#if FIRIN_ARGUMENT_LIMIT < 4 || FIRIN_ARGUMENT_LIMIT > 16
#error "FIRIN_ARGUMENT_LIMIT must be in 4..16"
#endif
#if FIRIN_ARGUMENT_LIMIT > 4 && (FIRIN_LOCAL_LIMIT <= 9 || FIRIN_ARGUMENT_LIMIT > FIRIN_LOCAL_LIMIT)
#error "expanded arguments require wide locals and sufficient local capacity"
#endif
/* Larger bootstrap arrays are opt-in and restricted to the wide scalar path. */
#ifndef FIRIN_ELEMENT_LIMIT
#define FIRIN_ELEMENT_LIMIT 4096
#endif
#if FIRIN_ELEMENT_LIMIT < 4096 || FIRIN_ELEMENT_LIMIT > 8192
#error "FIRIN_ELEMENT_LIMIT must be in 4096..8192"
#endif
#if FIRIN_ELEMENT_LIMIT > 4096 && FIRIN_LOCAL_LIMIT <= 9
#error "expanded arrays require wide locals"
#endif
enum { SOURCE_LIMIT=16*1024*1024, IMAX=FIRIN_IR_LIMIT, CMAX=262144, HDR=176, VMAX=FIRIN_LOCAL_LIMIT, SMAX=64, FMAX=FIRIN_FUNCTION_LIMIT, AMAX=FIRIN_ARGUMENT_LIMIT, ARG_BASE=528, FRAME=ARG_BASE+AMAX*8, CALLEE_FRAME=640, ARRAYMAX=FIRIN_ARRAY_LIMIT, ELEMENTMAX=FIRIN_ELEMENT_LIMIT, ARRAY_TOTAL_LIMIT=ARRAYMAX*ELEMENTMAX };
_Static_assert(FRAME>=560 && FRAME<=656,"outgoing argument region");
_Static_assert(AMAX<=VMAX,"parameter capacity");
enum Op { ICON, LOAD, STORE, ADD, SUB, MUL, XOR, MOD, LT, EQ, NE, JZ, JMP, READ, WRITE, EXIT, CALL, RET, END_BODY, BCON, CAST, ALOAD, ASTORE, SHL64, SHR64 };
enum Type { U64, BOOL, U8, U16, U32 };
typedef struct { enum Op op; uint64_t arg; size_t span; } Ins;
#include "../firin-bootstrap-b01/ir_storage.h"
#include "../firin-bootstrap-b01/cfg_workspace.h"
#include "../firin-bootstrap-b01/ssa_workspace.h"
#include "../firin-bootstrap-b01/workspace_group.h"
#include "../firin-bootstrap-b01/legacy_workspace.h"
#include "../firin-bootstrap-b01/fixup_storage.h"
static unsigned char *src, *code, elf[HDR];
static size_t code_capacity;
static char names[VMAX][64];
static enum Type local_types[VMAX];
typedef struct {char name[64];size_t length,offset;} FirinArray;
static FirinArray *arrays;
static size_t narr,elements,array_capacity;
static int find_array(const char *s){for(size_t i=0;i<narr;i++)if(!strcmp(s,arrays[i].name))return (int)i;return -1;}
static Ins *main_ir, *ir;
static size_t main_ir_capacity;
typedef struct { char name[64]; size_t argc, count, entry, fast_entry, nlocals, prefix; enum Type types[VMAX], result; Ins *body; size_t body_capacity; } Function;
static Function *funcs; static size_t nfunc,function_capacity;
static int in_function, inline_calls=1;
static int gf2_v108,gf2_v108_stats,v108_shift_seen,v108_enabled;
static unsigned v108_loops,v108_table_bytes,v108_emitted;
static int auto_v109,auto_v109_stats,v109_active,v109_explicit;
static unsigned v109_gf2_sparse;
static unsigned v111_window,v111_tables,v111_bytes;
static int v111_stats;
static int v112_pclmul,v112_mask,v112_stats;
static unsigned v112_paths,v112_code_bytes;
static int v113_adaptive,v113_stats;
static unsigned v113_selectors,v113_budget_fallback;
static int v114_general,v114_stats;
static unsigned v114_loops,v114_bytes,v114_proofs,v114_min_degree=64,v114_max_degree;
static int v115_cache,v115_mask,v115_stats,v115_active;
static size_t v115_slot;
static unsigned v115_sites;
static int v116_floor,v116_stats;
static int v118_affine_array,v118_affine_stats;
static unsigned v118_affine_sites;
static int v119_xor_array,v119_xor_stats;
static unsigned v119_xor_sites;
static int v119_xor_sse2;
static unsigned v119_xor_sse2_sites;
static int v120_dual,v120_dual_stats;
static unsigned v120_dual_sites;
static int v121_cell,v121_cell_stats;
static unsigned v121_cell_sites;
static int v123_signed,v123_signed_stats;
static unsigned v123_signed_sites;
static int v124_mod_cycle,v124_mod_cycle_stats;
static unsigned v124_mod_cycle_sites;
static int v125_cayley,v125_cayley_stats;
static unsigned v125_cayley_sites;
static int v126_xor_phase,v126_xor_phase_stats;
static unsigned v126_xor_phase_sites;
static int v127_ssa_parity,v127_ssa_parity_stats;
static unsigned v127_ssa_sites,v127_ssa_removed;
static int v128_floor_mask;
static int v129_entry_stack,v129_entry_stack_stats;
static unsigned v129_entry_stack_sites;
static unsigned v116_sites;
static int v116_gf2_near,v116_gf2_stats;
static unsigned v116_gf2_sites;
static int v116_gf2_fuse,v116_gf2_fuse_stats;
static unsigned v116_gf2_groups,v116_gf2_fused;
static size_t v116_gf2_table_at;
static size_t v116_field_slot,v116_field_encode_at,v116_field_decode_at;
static unsigned v116_field_sites;
static int v116_field_active,v116_field_stats;
#define V116_GF2_NEAR_BYTES (56u*64u*8u)
static int ipa_v97,ipa_v97_stats,eq_v98,eq_v98_stats;
static int auto_v99,auto_v99_stats,v99_ipa_auto,v99_cfg_auto,v99_fuse_auto,v99_alloc_auto;
static unsigned v99_fusions,v99_cfg_removed,v99_alloc_tried,v99_alloc_accepted,v99_loop_branches;
static size_t loop_depth, loop_start[SMAX], loop_break[SMAX];
static FirinCallFixup *calls; static size_t ncalls,call_capacity;
static size_t prefix;
static size_t len,pos,ni,n,nv,*offsets;
static FirinBranchFixup *fixes;
static size_t nf,fix_capacity;
static size_t io_fail_sites[CMAX/6], nio_fail;
static int optimize=1, vectorize=1, avx2=1, avx512=1, compose_arrays=1, reduce_compose=1, fold_init=1, virtual_arrays=1, dead_stores=1, bench_kernel=0, const_fold=1, const_calls=1, direct_regs=1, compact_mem=1, bench_tsc=0, strength_reduce=1, hoist_invariants=1, common_expr=1, schedule_pairs=1, super_opt=1, stream_live=1, pair_loop_opt=1, rotate_loop_opt=1, repeated_loop_opt=1, pair_simd=1, pair_avx2=1, pair_avx512=1, dependency_loop=1, pair_closed=1, super_lea=1, register_chain=1, array_reuse=1, recurrence_window=1, recurrence_even=1, odd_affine=1, pair_floor=1, hash_loop=1, io_fast=1, regression_fix=1;
static int pair_probe_only, pair_avx2_main;
static int wide_reg_cache,wide_live_alloc;
/* Explicit target policies; portable legacy remains default until measured. */
static int mul_policy,super_parallel,small_state,magic_rem,runtime_rem,range_rem,affine_fusion,affine_power;
static uint64_t pair_sse2_min=1, pair_avx2_min=32, pair_avx512_min=64;
static size_t timer_end,timer_base;
static int plan_only, virtual_main;
static size_t planned_array, planned_end;
static const unsigned locals[VMAX]={8,9,10,12,13,14,15,3,5};
static const unsigned scratch[]={0,1,2,6,7};
static uint64_t pooled[VMAX]; static size_t np;
static FirinLegacyWorkspace legacy;
static void fail(const char *s){fprintf(stderr,"FIRIN-V46: byte %zu: %s\n",pos,s);exit(1);}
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
static int reserved(const char *s){if(FIRIN_BORROWED_FD&&(!strcmp(s,"read64fd")||!strcmp(s,"write64fd")))return 1;const char *k[]={"let","set","while","if","else","end","exit","write64","input64","fn","return","break","continue","true","false","bool","u64","u8","u16","u32","array"};for(size_t i=0;i<sizeof(k)/sizeof(*k);i++)if(!strcmp(s,k[i]))return 1;return 0;}
static void ir_check_result(enum FirinBufferResult r){
    if(r==FIRIN_BUFFER_OOM)fail("IR allocation failed");
    if(r!=FIRIN_BUFFER_OK)fail("IR limit");
}
static size_t ins(enum Op op,uint64_t a){
    Ins **owner=in_function?&funcs[nfunc].body:&main_ir;
    size_t *capacity=in_function?&funcs[nfunc].body_capacity:&main_ir_capacity;
    size_t index=ni;
    ir_check_result(firin_ir_append(owner,capacity,&ni,IMAX,(Ins){op,a,pos}));
    ir=*owner;return index;
}
/* Preserve legacy optimizer workspace and zero tail until its IMAX
 * dependencies have been audited. Only parsed bodies allocate storage.
 * Parser growth happens before any optimizer borrows an IR pointer. */
static void seal_ir(void){
    ir_check_result(firin_ir_reserve(&main_ir,&main_ir_capacity,IMAX,IMAX));
    for(size_t f=0;f<nfunc;f++)
        ir_check_result(firin_ir_reserve(&funcs[f].body,&funcs[f].body_capacity,IMAX,IMAX));
    ir=main_ir;
}
static void release_ir(void){
    free(main_ir);main_ir=ir=NULL;main_ir_capacity=0;
    for(size_t f=0;f<nfunc;f++){free(funcs[f].body);funcs[f].body=NULL;funcs[f].body_capacity=0;}
}
static int find_function(const char *s){for(size_t i=0;i<nfunc;i++)if(!strcmp(s,funcs[i].name))return (int)i;return -1;}
static int unsigned_type(enum Type t){return t==U64||t==U8||t==U16||t==U32;}
static int narrow_type(enum Type t){return t==U8||t==U16||t==U32;}
static enum Type annotation(void){if(kw("u64"))return U64;if(kw("bool"))return BOOL;if(kw("u8"))return U8;if(kw("u16"))return U16;if(kw("u32"))return U32;fail("expected unsigned integer type or bool");return U64;}
static unsigned borrowed_fd(void){
    ws();if(!digit(src[pos]))fail("expected literal descriptor");
    unsigned fd=0;
    do{unsigned k=src[pos++]-'0';fd=fd*10+k;if(fd>1023)fail("descriptor outside 3..1023");}while(digit(src[pos]));
    if(fd<3)fail("descriptor outside 3..1023");
    return fd;
}
static void expr(unsigned d);
static void atom(unsigned d){
    if(d>=SMAX)fail("expression nesting limit");
    if(take("(")){expr(d+1);if(!take(")"))fail("expected )");return;}
    ws();if(digit(src[pos])){uint64_t v=0;do{unsigned x=src[pos++]-'0';if(v>(UINT64_MAX-x)/10)fail("literal overflow");v=v*10+x;}while(digit(src[pos]));ins(ICON,v);return;}
    if(kw("true")){ins(BCON,1);return;}
    if(kw("false")){ins(BCON,0);return;}
    if(kw("input64")){if(in_function)fail("input64 not permitted in function");ins(READ,0);return;}
    char s[64];name(s);
    if(FIRIN_BORROWED_FD&&!strcmp(s,"read64fd")){
        if(in_function)fail("descriptor I/O not permitted in function");
        if(!take("("))fail("expected ( after read64fd");
        unsigned fd=borrowed_fd();
        if(!take(")"))fail("expected ) after descriptor");
        ins(READ,fd);return;
    }
    if(take("(")){
        if(find_function(s)<0&&(!strcmp(s,"shl64")||!strcmp(s,"shr64"))){
            if(in_function)fail("V108 shifts currently main only");
            expr(d+1);if(!take(","))fail("expected shift literal");
            ws();if(!digit(src[pos]))fail("expected shift literal");
            unsigned k=0;do{unsigned digit_value=src[pos++]-'0';k=k*10+digit_value;if(k>63)fail("shift count outside 0..63");}while(digit(src[pos]));
            if(!take(")"))fail("expected ) after shift");
            ins(!strcmp(s,"shl64")?SHL64:SHR64,k);v108_shift_seen=1;return;
        }
        enum Type cast=BOOL;
        if(!strcmp(s,"u8"))cast=U8;else if(!strcmp(s,"u16"))cast=U16;else if(!strcmp(s,"u32"))cast=U32;else if(!strcmp(s,"u64"))cast=U64;
        if(cast!=BOOL){expr(d+1);if(!take(")"))fail("expected ) after cast");ins(CAST,cast);return;}
        int f=find_function(s);if(f<0)fail("unknown function");size_t argc=0;
        if(!take(")")){do{if(argc==AMAX)fail("argument limit");expr(d+1);argc++;}while(take(","));if(!take(")"))fail("expected )");}
        if(argc!=funcs[f].argc)fail("wrong argument count");
        ins(CALL,(uint64_t)f);return;
    }
    if(take("[")){
        int a=find_array(s);if(in_function||a<0)fail("unknown or inaccessible array");
        expr(d+1);if(!take("]"))fail("expected ]");ins(ALOAD,(uint64_t)a);return;
    }
    int i=lookup(s);if(i<0)fail("unknown variable");ins(LOAD,(uint64_t)i);
}
static void product(unsigned d){atom(d);for(;;){if(take("*")){atom(d);ins(MUL,0);}else if(take("%")){atom(d);ins(MOD,0);}else return;}}
static void sum(unsigned d){product(d);for(;;){if(take("+")){product(d);ins(ADD,0);}else if(take("-")){product(d);ins(SUB,0);}else return;}}
static void xors(unsigned d){sum(d);while(take("^")){sum(d);ins(XOR,0);}}
static void expr(unsigned d){xors(d);enum Op op;if(take("=="))op=EQ;else if(take("!="))op=NE;else if(take("<"))op=LT;else return;xors(d);ins(op,0);}
static void block(unsigned depth){
    if(depth>=SMAX)fail("block nesting limit");
    for(;;){blanks();if(pos==len||peek("end")||peek("else")||peek("exit"))return;
        if(kw("return")){if(!in_function)fail("return outside function");expr(0);ins(RET,0);eol();}
        else if(kw("break")){if(!loop_depth)fail("break outside loop");size_t j=ins(JMP,loop_break[loop_depth-1]);loop_break[loop_depth-1]=j;eol();}
        else if(kw("continue")){if(!loop_depth)fail("continue outside loop");ins(JMP,loop_start[loop_depth-1]);eol();}
        else if(kw("set")){char s[64];name(s);
            if(take("[")){int a=find_array(s);if(in_function||a<0)fail("unknown or inaccessible array");expr(0);if(!take("]")||!take("="))fail("expected ] =");expr(0);ins(ASTORE,(uint64_t)a);}
            else {int i=lookup(s);if(i<0)fail("unknown variable");if(!take("="))fail("expected =");expr(0);ins(STORE,(uint64_t)i);}eol();}
        else if(FIRIN_BORROWED_FD&&kw("write64fd")){
            if(in_function)fail("descriptor I/O not permitted in function");
            unsigned fd=borrowed_fd();
            if(!take(","))fail("expected comma after descriptor");
            expr(0);ins(WRITE,fd);eol();
        }
        else if(kw("write64")){if(in_function)fail("write64 not permitted in function");expr(0);ins(WRITE,0);eol();}
        else if(kw("while")){size_t start=ni;expr(0);size_t j=ins(JZ,0);eol();
            if(loop_depth==SMAX)fail("loop nesting limit");
            loop_start[loop_depth]=start;loop_break[loop_depth++]=IMAX;
            block(depth+1);if(!kw("end"))fail("expected end");eol();ins(JMP,start);ir[j].arg=ni;
            size_t k=loop_break[--loop_depth];while(k!=IMAX){size_t next=ir[k].arg;ir[k].arg=ni;k=next;}}
        else if(kw("if")){expr(0);size_t j=ins(JZ,0);eol();block(depth+1);if(kw("else")){eol();size_t end=ins(JMP,0);ir[j].arg=ni;block(depth+1);ir[end].arg=ni;}else ir[j].arg=ni;if(!kw("end"))fail("expected end");eol();}
        else fail("expected statement (let only in declaration prefix)");
    }
}
static void declarations(void){
    blanks();while(kw("let")){char s[64];name(s);if(reserved(s)||find_function(s)>=0||find_array(s)>=0||lookup(s)>=0||nv==VMAX)fail("reserved, duplicate or too many variables");enum Type t=take(":")?annotation():U64;if(!take("="))fail("expected =");expr(0);ins(STORE,nv);local_types[nv]=t;strcpy(names[nv++],s);eol();blanks();}
    prefix=ni;
}
static void parse_function(void){
    if(nfunc>=FMAX)fail("function limit");
    /* No Function pointer is retained across parsing another definition.
     * IR and call references retain numeric function IDs, not addresses. */
    void *grown;size_t capacity;
    enum FirinBufferResult r=firin_buffer_reserve(funcs,function_capacity,nfunc+1,
                                                  FMAX,sizeof(*funcs),&grown,&capacity);
    if(r==FIRIN_BUFFER_OOM)fail("function allocation failed");
    if(r!=FIRIN_BUFFER_OK)fail("function limit");
    funcs=grown;function_capacity=capacity;
    Function *f=&funcs[nfunc];*f=(Function){0};name(f->name);
    if(reserved(f->name)||find_function(f->name)>=0)fail("reserved or duplicate function");
    if(!take("("))fail("expected (");
    nv=0;
    if(!take(")")){do{char p[64];name(p);if(nv==AMAX||reserved(p)||lookup(p)>=0)fail("invalid parameter");local_types[nv]=take(":")?annotation():U64;strcpy(names[nv++],p);}while(take(","));if(!take(")"))fail("expected )");}
    f->argc=nv;f->result=take("->")?annotation():U64;eol();
    in_function=1;ir=f->body;ni=0;declarations();block(0);
    if(!kw("end")){fail("expected function end");}eol();ins(END_BODY,0);
    f->count=ni;f->nlocals=nv;f->prefix=prefix;memcpy(f->types,local_types,nv*sizeof(*local_types));ir=main_ir;ni=0;nv=0;in_function=0;nfunc++;
}
static void array_declarations(void){
    while(kw("array")){
        if(narr==ARRAYMAX)fail("array count limit");
        char s[64];name(s);if(reserved(s)||find_function(s)>=0||find_array(s)>=0)fail("reserved or duplicate array");
        if(!take("[")){fail("expected [");}
        ws();size_t count=0;
        if(!digit(src[pos]))fail("array length must be literal");
        while(digit(src[pos])){unsigned v=src[pos++]-'0';if(count>(ELEMENTMAX-v)/10)fail("array length limit");count=count*10+v;}
        if(!count||!take("]"))fail("invalid array length");
        if(count>ARRAY_TOTAL_LIMIT-elements)fail("aggregate array element limit");
        void *grown;size_t capacity;
        enum FirinBufferResult r=firin_buffer_reserve(arrays,array_capacity,narr+1,
                                                       ARRAYMAX,sizeof(*arrays),&grown,&capacity);
        if(r==FIRIN_BUFFER_OOM)fail("array allocation failed");
        if(r!=FIRIN_BUFFER_OK)fail("array count limit");
        arrays=grown;array_capacity=capacity;
        arrays[narr]=(FirinArray){0};
        strcpy(arrays[narr].name,s);arrays[narr].length=count;arrays[narr++].offset=FRAME+elements*8;elements+=count;
        eol();blanks();
    }
}
static void parse(void){
    blanks();while(kw("fn")){parse_function();blanks();}array_declarations();declarations();
    block(0);if(!kw("exit"))fail("expected final exit");expr(0);ins(EXIT,0);eol();blanks();if(pos!=len)fail("trailing input");
}
/* The parser emits a linear typed stack IR. All branch targets must have an
 * empty expression stack. No declaration is permitted inside a branch. */
/* All control flow is confined to the body after the initialized declaration
 * prefix. Function parameters are initialized at entry; calls target earlier
 * definitions only. This is a bounded structural CFG invariant, not SSA. */
/* Bounded graph walk: each reachable edge is visited once. No function can
 * reach its synthetic end marker. Cycles are permitted (termination is not
 * promised), but every possible normal return must carry the declared type. */
static void verify_cfg(void){
    enum FirinCfgResult r=firin_cfg_walk(ir,ni,&pos);
    if(r==FIRIN_CFG_OOM)fail("CFG allocation failed");
    if(r==FIRIN_CFG_EDGE)fail("CFG edge outside body");
    if(r==FIRIN_CFG_REACHABLE_END)fail("reachable function end without return");
    if(r!=FIRIN_CFG_OK)fail("invalid IR termination");
}
static void verify_body(size_t argc,size_t limit,int function,const enum Type *types,enum Type result){enum Type st[SMAX];size_t d=0;unsigned init=(1u<<argc)-1;unsigned char *boundary=firin_workspace_new(ni?ni:1,sizeof(*boundary));if(!boundary)fail("IR boundary allocation failed");
    for(size_t i=0;i<ni;i++){Ins x=ir[i];pos=x.span;boundary[i]=(d==0);
        switch(x.op){
        case ICON:case READ:case LOAD:case BCON:
            if(function&&x.op==READ)fail("function read");
            if(x.op==READ&&x.arg&&(!FIRIN_BORROWED_FD||x.arg<3||x.arg>1023))fail("invalid read descriptor");
            if(x.op==LOAD&&(x.arg>=nv||!(init&(1u<<x.arg))))fail("uninitialized load");
            if(d==SMAX)fail("IR stack limit");
            if(x.op==BCON&&x.arg>1)fail("invalid bool literal");
            st[d++]=x.op==LOAD?types[x.arg]:x.op==BCON?BOOL:U64;break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            if(d<2)fail("binary stack underflow");
            if(x.op==EQ||x.op==NE){if(st[d-1]!=st[d-2])fail("comparison type mismatch");}
            else if(st[d-1]!=st[d-2]||!unsigned_type(st[d-1]))fail("binary operation requires matching unsigned types");
            --d;
            /* Arithmetic carries the verified result width into codegen.
             * Recomputed after inlining; never trust parser annotations. */
            if(x.op<LT)ir[i].arg=st[d-1];
            else st[d-1]=BOOL;
            break;
        case ALOAD:
            if(function||x.arg>=narr||!d||st[d-1]!=U64)fail("array index requires u64");
            st[d-1]=U64;break;
        case ASTORE:
            if(function||i<prefix||x.arg>=narr||d!=2||st[0]!=U64||st[1]!=U64)fail("array store requires u64 index and value");
            d=0;break;
        case SHL64:case SHR64:if(!d||st[d-1]!=U64||x.arg>63)fail("shift requires u64 and literal 0..63");break;
        case CAST:
            if(!d||!unsigned_type(st[d-1])||x.arg>U32||!unsigned_type((enum Type)x.arg))fail("cast requires unsigned integer");
            st[d-1]=(enum Type)x.arg;break;
        case CALL:{
            if(x.arg>=limit)fail("bad function index");
            size_t argc=funcs[x.arg].argc;if(d<argc)fail("call stack underflow");
            for(size_t j=0;j<argc;j++)if(st[d-argc+j]!=funcs[x.arg].types[j])fail("call argument type mismatch");
            d-=argc;if(d==SMAX)fail("call stack limit");st[d++]=funcs[x.arg].result;break;
        }
        case STORE:case WRITE:case EXIT:case RET:
            if(x.op==WRITE&&x.arg&&(!FIRIN_BORROWED_FD||x.arg<3||x.arg>1023))fail("invalid write descriptor");
            if(d!=1)fail("statement requires one value");
            if(x.op==STORE){if(x.arg>=nv||st[0]!=types[x.arg])fail("local type mismatch");}else if(x.op==RET){if(st[0]!=result)fail("return type mismatch");}else if(st[0]!=U64)fail("statement requires u64");
            d=0;if(x.op==STORE){if(x.arg>=nv)fail("bad local");unsigned bit=1u<<x.arg;if(i<prefix){if(init&bit)fail("duplicate initialization");init|=bit;}else if(!(init&bit))fail("store before initialization");}
            if(function&&(x.op==EXIT||x.op==WRITE))fail("function I/O or exit");
            if(x.op==RET&&(!function||i<prefix))fail("invalid return");
            if(x.op==EXIT&&(function||i+1!=ni))fail("invalid exit");
            break;
        case JZ:if(d!=1||st[0]!=BOOL)fail("condition requires bool comparison");d=0;break;
        case JMP:if(d)fail("nonempty jump stack");break;
        case END_BODY:if(d||!function||i+1!=ni)fail("invalid body end");break;
        default:fail("unknown IR operation");
        }
    }
    if(d||!ni||init!=(1u<<nv)-1||ir[ni-1].op!=(function?END_BODY:EXIT))fail("invalid IR termination");
    for(size_t i=0;i<ni;i++)if(ir[i].op==JZ||ir[i].op==JMP){if(i<prefix||ir[i].arg<prefix||ir[i].arg>=ni||!boundary[ir[i].arg])fail("invalid branch target");}
    free(boundary);verify_cfg();
}
static void verify(void){
    size_t main_count=ni,main_locals=nv,main_prefix=prefix;
    for(size_t f=0;f<nfunc;f++){ir=funcs[f].body;ni=funcs[f].count;nv=funcs[f].nlocals;prefix=funcs[f].prefix;verify_body(funcs[f].argc,f,1,funcs[f].types,funcs[f].result);}
    ir=main_ir;ni=main_count;nv=main_locals;prefix=main_prefix;verify_body(0,nfunc,0,local_types,U64);
}
/* Bounded symbolic inlining: only total wrapping arithmetic and typed comparisons, no I/O,
 * control flow, traps or calls left in the template. Local assignments
 * become pure expressions of entry arguments. */
enum { TMAX=64, INLINE_BUDGET=256 };
typedef struct { size_t count; Ins code[TMAX]; } Template;
static Template *templates, sym[VMAX], eval[SMAX];
static int total_op(enum Op op){return op==ADD||op==SUB||op==MUL||op==XOR||op==LT||op==EQ||op==NE;}
static int template_for(size_t f){
    Function *fn=&funcs[f];size_t d=0;
    memset(sym,0,sizeof(sym));
    for(size_t j=0;j<fn->argc;j++){sym[j].count=1;sym[j].code[0]=(Ins){LOAD,j,0};}
    for(size_t i=0;i<fn->count;i++){
        Ins x=fn->body[i];
        if(x.op==ICON||x.op==BCON){eval[d].count=1;eval[d++].code[0]=x;}
        else if(x.op==LOAD){if(!sym[x.arg].count)return 0;eval[d++]=sym[x.arg];}
        else if(total_op(x.op)){
            Template *a=&eval[d-2],*b=&eval[d-1];
            if(a->count+b->count+1>TMAX)return 0;
            memcpy(a->code+a->count,b->code,b->count*sizeof(Ins));a->count+=b->count;a->code[a->count++]=x;d--;
        }else if(x.op==CAST){
            Template *a=&eval[d-1];if(a->count==TMAX)return 0;a->code[a->count++]=x;
        }else if(x.op==STORE){sym[x.arg]=eval[--d];}
        else if(x.op==RET){templates[f]=eval[d-1];return 1;}
        else return 0;
    }
    return 0;
}
#include "../firin-bootstrap-b01/inline_workspace.h"
/* V97 interprocedural affine summaries in Z/(2^64).
 * All reachable paths must terminate and be total. Explore forward
 * branches conservatively, requiring identical affine return on every
 * path. Calls may compose only earlier proved total summaries.
 * Unknown total nonlinear values are opaque, never guessed.
 * A trapping MOD or reachable cycle rejects the entire summary.
 * Bounded by 1024 visited instructions and 16 branch nesting levels. */
typedef struct {uint64_t c[AMAX],bias;unsigned valid;} V97Affine;
typedef struct {V97Affine local[VMAX],stack[SMAX];unsigned d;} V97State;
typedef struct {V97Affine result;unsigned valid,returns,budget;} V97Proof;
static V97Affine *v97_summary;
static unsigned v97_proved,v97_rewritten,v97_saved,v97_direct_calls;
static V97Affine v97_const(uint64_t x){
    V97Affine a={{0},x,1};return a;
}
static int v97_is_const(V97Affine a){
    if(!a.valid)return 0;
    for(unsigned k=0;k<AMAX;k++)if(a.c[k])return 0;
    return 1;
}
static int v97_equal(V97Affine a,V97Affine b){
    if(!a.valid||!b.valid||a.bias!=b.bias)return 0;
    for(unsigned k=0;k<AMAX;k++)if(a.c[k]!=b.c[k])return 0;
    return 1;
}
static V97Affine v97_scale(V97Affine a,uint64_t x){
    if(!x)return v97_const(0);
    if(!a.valid)return a;
    a.bias*=x;
    for(unsigned k=0;k<AMAX;k++)a.c[k]*=x;
    return a;
}
static V97Affine v97_add(V97Affine a,V97Affine b,int sub){
    if(!a.valid||!b.valid)return (V97Affine){{0},0,0};
    a.bias=sub?a.bias-b.bias:a.bias+b.bias;
    for(unsigned k=0;k<AMAX;k++)a.c[k]=sub?a.c[k]-b.c[k]:a.c[k]+b.c[k];
    return a;
}
static V97Affine v97_binary(enum Op op,V97Affine a,V97Affine b){
    int ac=v97_is_const(a),bc=v97_is_const(b);
    switch(op){
    case ADD:return v97_add(a,b,0);
    case SUB:return v97_add(a,b,1);
    case MUL:
        if(ac)return v97_scale(b,a.bias);
        if(bc)return v97_scale(a,b.bias);
        break;
    case XOR:
        if(v97_equal(a,b))return v97_const(0);
        if(ac&&bc)return v97_const(a.bias^b.bias);
        if(ac&&!a.bias)return b;
        if(bc&&!b.bias)return a;
        break;
    case LT:case EQ:case NE:
        if(v97_equal(a,b))return v97_const(op==EQ);
        if(ac&&bc)return v97_const(op==LT?a.bias<b.bias:op==EQ?a.bias==b.bias:a.bias!=b.bias);
        break;
    case MOD:
        if(bc&&b.bias==1)return v97_const(0);
        if(ac&&bc&&b.bias)return v97_const(a.bias%b.bias);
        break;
    default:break;
    }
    return (V97Affine){{0},0,0};
}
static int v97_walk(unsigned f,unsigned pc,V97State state,V97Proof *p,unsigned depth){
    const Function *fn=&funcs[f];
    if(depth>16)return 0;
    while(pc<fn->count){
        if(!p->budget)return 0;
        p->budget--;
        Ins x=fn->body[pc++];V97Affine a,b;
        switch(x.op){
        case ICON:case BCON:state.stack[state.d++]=v97_const(x.arg);break;
        case LOAD:state.stack[state.d++]=state.local[x.arg];break;
        case STORE:state.local[x.arg]=state.stack[--state.d];break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            b=state.stack[--state.d];a=state.stack[state.d-1];
            if(x.op<LT&&x.arg!=U64)return 0;
            if(x.op==MOD&&(!v97_is_const(b)||!b.bias))return 0;
            state.stack[state.d-1]=v97_binary(x.op,a,b);break;
        case CAST:
            if(x.arg!=U64)return 0;
            break;
        case CALL:{
            if(x.arg>=f||!v97_summary[x.arg].valid)return 0;
            unsigned argc=(unsigned)funcs[x.arg].argc;state.d-=argc;
            V97Affine summary=v97_summary[x.arg],out=v97_const(summary.bias);
            for(unsigned k=0;k<argc;k++)if(summary.c[k])out=v97_add(out,v97_scale(state.stack[state.d+k],summary.c[k]),0);
            state.stack[state.d++]=out;break;
        }
        case JZ:
            a=state.stack[--state.d];
            if(v97_is_const(a)){
                if(!a.bias){if(x.arg<pc)return 0;pc=(unsigned)x.arg;}
            }else{
                if(x.arg<pc||!v97_walk(f,(unsigned)x.arg,state,p,depth+1))return 0;
            }
            break;
        case JMP:
            if(x.arg<pc)return 0;
            pc=(unsigned)x.arg;break;
        case RET:
            a=state.stack[--state.d];
            if(!a.valid)return 0;
            if(p->returns&&!v97_equal(p->result,a))return 0;
            p->result=a;p->returns++;return 1;
        default:return 0;
        }
    }
    return 0;
}
static void v97_summarize(void){
    if(!ipa_v97||!optimize)return;
    memset(v97_summary,0,nfunc*sizeof(*v97_summary));
    v97_proved=v97_rewritten=v97_saved=v97_direct_calls=0;
    for(unsigned f=0;f<nfunc;f++){
        Function *fn=&funcs[f];int eligible=fn->result==U64;
        for(unsigned k=0;k<fn->nlocals;k++)if(fn->types[k]!=U64)eligible=0;
        if(!eligible)continue;
        V97State state={0};V97Proof proof={0};proof.budget=1024;
        for(unsigned k=0;k<fn->argc;k++){state.local[k]=v97_const(0);state.local[k].c[k]=1;}
        if(!v97_walk(f,0,state,&proof,0)||!proof.returns)continue;
        V97Affine a=proof.result;
        if(v99_ipa_auto){
            unsigned terms=0;int projection=!a.bias;
            for(unsigned k=0;k<fn->argc;k++)if(a.c[k]){terms++;if(a.c[k]!=1)projection=0;}
            if(!projection||terms!=1||fn->count<=3)continue;
        }
        v97_summary[f]=a;v97_proved++;
        Ins out[4*AMAX+4];unsigned count=0,terms=0;
        for(unsigned k=0;k<fn->argc;k++)if(a.c[k]){
            out[count++]=(Ins){LOAD,k,0};
            if(a.c[k]!=1){out[count++]=(Ins){ICON,a.c[k],0};out[count++]=(Ins){MUL,U64,0};}
            if(terms++)out[count++]=(Ins){ADD,U64,0};
        }
        if(a.bias||!terms){
            out[count++]=(Ins){ICON,a.bias,0};
            if(terms)out[count++]=(Ins){ADD,U64,0};
        }
        out[count++]=(Ins){RET,0,0};out[count++]=(Ins){END_BODY,0,0};
        if(count<fn->count){
            v97_saved+=(unsigned)fn->count-count;v97_rewritten++;
            memcpy(fn->body,out,count*sizeof(Ins));fn->count=count;fn->prefix=0;fn->nlocals=fn->argc;
        }
        if(ipa_v97_stats)fprintf(stderr,"V97_SUMMARY function=%u returns=%u ir=%zu coeff=%llu,%llu,%llu,%llu bias=%llu\n",
            f,proof.returns,fn->count,(unsigned long long)a.c[0],(unsigned long long)a.c[1],
            (unsigned long long)a.c[2],(unsigned long long)a.c[3],(unsigned long long)a.bias);
    }
}
static void inline_ir(void){
    if(!optimize||!inline_calls)return;
    for(size_t f=0;f<nfunc;f++){
        Function *fn=&funcs[f];fn->count=inline_body(fn->body,fn->count,&fn->prefix);
        (void)template_for(f);
    }
    ni=inline_body(main_ir,ni,&prefix);
}
/* Optional post-verification SSA analysis; no changes to executable IR.
 * Conservative non-pruned SSA: a join defines every local and effect token.
 * All reachable joins are after the declaration prefix. A synthetic root
 * provides function parameters and initial effect, even for entry loops.
 * Stack expressions never cross block boundaries (verified stack IR).
 * Effects serialize reads/writes, memory, calls and trapping modulo.
 * Bounded static storage, one pass over blocks and edges, no recursion. */
enum { SSA_EFFECT=5, SSA_VOID=6, SSA_SLOTS=VMAX+1, SSA_MAX=IMAX*(VMAX+3)+VMAX+4 };
typedef struct {
    size_t first,last,succ[2],ns,preds,sole;
    unsigned reachable,done;
    unsigned in[SSA_SLOTS],out[SSA_SLOTS];
} SSABlock;
typedef struct {unsigned block,type;size_t order;} SSAValue;
static SSABlock *sb;
static SSAValue *sv; /* shared by mutually exclusive phases */
static unsigned *sl,*sq,sn,sc;
static unsigned char *leader;
static FirinSsaSizes ssa_bounds;
static int dump_ssa,dump_liveness,dump_allocation,ssa_native,ssa_schedule,ssa_schedule_stats,ssa_memory,ssa_forward=1,ssa_memory_stats,ssa_reuse,ssa_reuse_stats,ssa_identity,ssa_identity_stats,ssa_cost,ssa_cost_stats,auto_math,auto_math_stats,auto_target,auto_budget,ssa_virtual,ssa_virtual_stats,virtual_stable,virtual_stable_stats,auto_safe,auto_safe_stats,poly_block,poly_stats,matrix_jump,matrix_stats,micro_start,micro_stats,bench_ssa_tsc;
static int invariant_cell=1, dynamic_reduce_simd=1;
static int simd_v93,simd_v93_stats,fuse_v94,fuse_v94_stats,super_v95,super_v95_stats,cfg_v96,cfg_v96_stats;
static uint64_t v93_sse_min=4,v93_avx_min=16,v93_zmm_min=64;
/* Sparse def-use chains and reverse CFG traversal. Phi operands are
 * edge uses at predecessor exits, not ordinary uses in the join. */
enum { LIVE_USE_MAX=SSA_MAX*(AMAX+2)+2*(IMAX+1)*SSA_SLOTS,
       LIVE_PAIR_MAX=2000000 };
typedef struct {unsigned block,next,edge;} LiveUse;
typedef struct {unsigned from,next;} LivePred;
static LiveUse *lu;
static LivePred *lp;
static unsigned *lu_head,*lp_head,*ssa_live_in,*ssa_live_out;
static unsigned *live_queue,*live_in_count,*live_out_count;
static unsigned lu_count,lp_count,live_pairs;
/* Conservative convex intervals over source-layout positions. Phi
 * definitions occur at block entry; phi uses at predecessor exit.
 * Cross-block liveness expands the envelope, including backedges.
 * Five abstract registers: no physical ABI/clobber promises yet.
 * Whole-value spills, unique slots, no insertion or native lowering. */
enum { ALLOC_REGS=5 };
typedef struct {unsigned first,last,reg,spill;} AllocInterval;
static AllocInterval *ai;
static unsigned *alloc_order;
static size_t shared_value_capacity;
static void shared_values_end(void){
    free(sv);sv=NULL;free(ai);ai=NULL;free(alloc_order);alloc_order=NULL;
    shared_value_capacity=0;
}
static void shared_values_begin(size_t capacity){
    if(!capacity||capacity>SSA_MAX||shared_value_capacity)fail("SSA shared workspace custody");
    FirinWorkspaceSlot slots[]={{capacity,sizeof(*sv),NULL},
        {capacity,sizeof(*ai),NULL},{capacity,sizeof(*alloc_order),NULL}};
    if(!firin_group_allocate(slots,sizeof(slots)/sizeof(*slots)))fail("SSA value allocation failed");
    sv=slots[0].data;ai=slots[1].data;alloc_order=slots[2].data;
    shared_value_capacity=capacity;
}
/* Diagnostic graph and shared value ownership are per body. Native codegen
 * acquires its own independent lifetime after diagnostics complete.
 * No pointer relocates while graph traversal or allocation is active. */
static void ssa_workspace_end(void){
    free(sb);sb=NULL;free(sl);sl=NULL;free(sq);sq=NULL;free(leader);leader=NULL;
    free(lu);lu=NULL;free(lp);lp=NULL;free(lu_head);lu_head=NULL;free(lp_head);lp_head=NULL;
    free(ssa_live_in);ssa_live_in=NULL;free(ssa_live_out);ssa_live_out=NULL;
    free(live_queue);live_queue=NULL;free(live_in_count);live_in_count=NULL;
    free(live_out_count);live_out_count=NULL;
    shared_values_end();ssa_bounds=(FirinSsaSizes){0};
}
static void ssa_workspace_begin(size_t count){
    if(count>IMAX||!firin_ssa_sizes(count,VMAX,AMAX,&ssa_bounds)||
       ssa_bounds.values>SSA_MAX||ssa_bounds.uses>LIVE_USE_MAX)
        fail("SSA workspace limit");
    shared_values_begin(ssa_bounds.values);
#define SSA_NEW(ptr,capacity) do{ \
    (ptr)=firin_workspace_new((capacity),sizeof(*(ptr))); \
    if(!(ptr)){ssa_workspace_end();fail("SSA workspace allocation failed");} \
}while(0)
    SSA_NEW(sb,ssa_bounds.blocks);SSA_NEW(sl,ssa_bounds.blocks);
    SSA_NEW(sq,ssa_bounds.blocks);SSA_NEW(leader,ssa_bounds.blocks);
    if(dump_liveness){
        SSA_NEW(lu,ssa_bounds.uses);SSA_NEW(lp,ssa_bounds.preds);
        SSA_NEW(lu_head,ssa_bounds.values);SSA_NEW(lp_head,ssa_bounds.blocks);
        SSA_NEW(ssa_live_in,ssa_bounds.blocks);SSA_NEW(ssa_live_out,ssa_bounds.blocks);
        SSA_NEW(live_queue,ssa_bounds.blocks);SSA_NEW(live_in_count,ssa_bounds.blocks);
        SSA_NEW(live_out_count,ssa_bounds.blocks);
    }
#undef SSA_NEW
}
static void alloc_touch(unsigned id,unsigned at){
    if(!dump_allocation||sv[id].type>=SSA_EFFECT)return;
    if(at<ai[id].first)ai[id].first=at;
    if(at>ai[id].last)ai[id].last=at;
}
static int alloc_compare(const void *a,const void *b){
    unsigned x=*(const unsigned *)a,y=*(const unsigned *)b;
    if(ai[x].first!=ai[y].first)return ai[x].first<ai[y].first?-1:1;
    if(ai[x].last!=ai[y].last)return ai[x].last<ai[y].last?-1:1;
    return x<y?-1:x>y;
}
static unsigned allocation_plan(int report){
    unsigned count=0,slots=0,peak=0,active[ALLOC_REGS]={0};
    for(unsigned id=1;id<=sn;id++)if(sv[id].type<SSA_EFFECT)alloc_order[count++]=id;
    qsort(alloc_order,count,sizeof(*alloc_order),alloc_compare);
    for(unsigned j=0;j<count;j++){
        unsigned id=alloc_order[j],free_reg=ALLOC_REGS,far=0;
        for(unsigned k=0;k<ALLOC_REGS;k++){
            if(active[k]&&ai[active[k]].last<ai[id].first)active[k]=0;
            if(!active[k]&&free_reg==ALLOC_REGS)free_reg=k;
            if(active[k]&&(!active[far]||ai[active[k]].last>ai[active[far]].last))far=k;
        }
        if(free_reg<ALLOC_REGS){active[free_reg]=id;ai[id].reg=free_reg+1;}
        else if(ai[active[far]].last>ai[id].last){
            unsigned old=active[far];ai[old].reg=0;ai[old].spill=++slots;
            active[far]=id;ai[id].reg=far+1;
        }else ai[id].spill=++slots;
        unsigned used=0;for(unsigned k=0;k<ALLOC_REGS;k++)if(active[k])used++;
        if(used>peak)peak=used;
    }
    for(unsigned j=0;j<count;j++){
        unsigned id=alloc_order[j];AllocInterval a=ai[id];
        if((a.reg==0)==(a.spill==0))fail("allocation location invariant");
        if(report)fprintf(stderr,"{\"kind\":\"allocation\",\"value\":%u,\"first\":%u,\"last\":%u,\"register\":%u,\"spill\":%u}\n",id,a.first,a.last,a.reg,a.spill);
    }
    if(report)fprintf(stderr,"{\"kind\":\"allocation_summary\",\"values\":%u,\"register_budget\":%u,\"peak_active\":%u,\"spills\":%u}\n",count,ALLOC_REGS,peak,slots);
    return slots;
}
static void live_use(unsigned id,unsigned block,unsigned edge){
    if(!dump_liveness||sv[id].type>=SSA_EFFECT)return;
    if(lu_count+1>=ssa_bounds.uses)fail("liveness use limit");
    unsigned k=++lu_count;lu[k]=(LiveUse){block,lu_head[id],edge};lu_head[id]=k;
}
static void live_mark(unsigned id,unsigned b,unsigned out){
    unsigned *mark=out?ssa_live_out:ssa_live_in;
    if(mark[b]==id)return;
    mark[b]=id;
    alloc_touch(id,b?(unsigned)(2*(out?sb[b].last:sb[b].first)+1):0);
    if(++live_pairs>LIVE_PAIR_MAX)fail("liveness report limit");
    if(out)live_out_count[b]++;else live_in_count[b]++;
    fprintf(stderr,"{\"kind\":\"live\",\"value\":%u,\"block\":%u,\"side\":\"%s\"}\n",id,b,out?"out":"in");
}
static void live_seed(unsigned id,unsigned b,unsigned *tail){
    if(b==sv[id].block||ssa_live_in[b]==id)return;
    if(*tail>=ssa_bounds.blocks)fail("liveness queue limit");
    live_mark(id,b,0);live_queue[(*tail)++]=b;
}
static void live_report(void){
    /* These per-body arrays were zero initialized at workspace entry. */
    lp_count=live_pairs=0;
    for(unsigned b=0;b<sc;b++)if(sb[b].reachable){
        for(size_t j=0;j<sb[b].ns;j++){
            unsigned to=(unsigned)sb[b].succ[j],k=++lp_count;
            if(k>=ssa_bounds.preds)fail("liveness predecessor limit");
            lp[k]=(LivePred){b,lp_head[to]};lp_head[to]=k;
        }
    }
    for(unsigned id=1;id<=sn;id++){
        if(sv[id].type>=SSA_EFFECT)continue;
        unsigned tail=0;
        for(unsigned k=lu_head[id];k;k=lu[k].next){
            unsigned b=lu[k].block;
            if(lu[k].edge)live_mark(id,b,1);
            live_seed(id,b,&tail);
        }
        for(unsigned j=0;j<tail;j++){
            unsigned b=live_queue[j];
            for(unsigned k=lp_head[b];k;k=lp[k].next){
                unsigned pred=lp[k].from;live_mark(id,pred,1);live_seed(id,pred,&tail);
            }
        }
    }
    for(unsigned b=0;b<sc;b++)if(sb[b].reachable)
        fprintf(stderr,"{\"kind\":\"pressure\",\"block\":%u,\"live_in\":%u,\"live_out\":%u}\n",b,live_in_count[b],live_out_count[b]);
}
static const char *const ssa_ops[]={"icon","load","store","add","sub","mul","xor","mod","lt","eq","ne","jz","jmp","read","write","exit","call","ret","end","bcon","cast","aload","astore"};
static unsigned ssa_node(unsigned block,size_t at,unsigned type,const char *op,uint64_t arg,const unsigned *inputs,size_t count){
    if(sn+1>=ssa_bounds.values)fail("SSA value limit");
    unsigned id=++sn;sv[id]=(SSAValue){block,type,at};
    if(dump_allocation&&type<SSA_EFFECT){
        unsigned point=block?(unsigned)(2*at+(!strcmp(op,"phi")?1:2)):0;
        ai[id]=(AllocInterval){point,point,0,0};
    }
    for(size_t k=0;k<count;k++){
        if(!inputs[k]||inputs[k]>=id)fail("SSA undefined operand");
        live_use(inputs[k],block,0);
        alloc_touch(inputs[k],block?(unsigned)(2*at+2):0);
    }
    fprintf(stderr,"{\"kind\":\"value\",\"id\":%u,\"block\":%u,\"at\":%zu,\"type\":%u,\"op\":\"%s\",\"arg\":\"%llu\",\"inputs\":[",id,block,at,type,op,(unsigned long long)arg);
    for(size_t k=0;k<count;k++)fprintf(stderr,"%s%u",k?",":"",inputs[k]);
    fputs("]}\n",stderr);return id;
}
static void ssa_edge(unsigned from,unsigned to){
    SSABlock *b=&sb[from];
    if(b->ns&&b->succ[0]==to)return;
    if(b->ns>=2||to>=sc)fail("SSA edge limit");
    b->succ[b->ns++]=to;
}
static void ssa_block(unsigned b,const Ins *body,const enum Type *types,size_t vars){
    SSABlock *q=&sb[b];unsigned env[SSA_SLOTS],stack[SMAX],d=0;
    memcpy(env,q->in,sizeof(env));
    for(size_t j=q->first;j<q->last;j++){
        Ins x=body[j];unsigned inputs[AMAX+2],count=0,type=SSA_VOID,effect=0,push=0,v;
        switch(x.op){
        case ICON:case BCON:type=x.op==ICON?U64:BOOL;push=1;break;
        case LOAD:
            if(!env[x.arg])fail("SSA uninitialized local");
            inputs[count++]=env[x.arg];type=types[x.arg];push=1;break;
        case STORE:
            inputs[count++]=stack[--d];type=types[x.arg];
            if(sv[inputs[0]].type!=type){fail("SSA store type");}
            break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            inputs[1]=stack[--d];inputs[0]=stack[--d];count=2;
            if(sv[inputs[0]].type!=sv[inputs[1]].type)fail("SSA binary type");
            type=x.op>=LT?BOOL:(unsigned)x.arg;push=1;effect=x.op==MOD;break;
        case CAST:case ALOAD:
            inputs[count++]=stack[--d];type=x.op==CAST?(unsigned)x.arg:U64;
            effect=x.op==ALOAD;push=1;break;
        case READ:type=U64;effect=1;push=1;break;
        case CALL:
            count=funcs[x.arg].argc;d-=(unsigned)count;
            for(size_t k=0;k<count;k++)inputs[k]=stack[d+k];
            type=funcs[x.arg].result;effect=1;push=1;break;
        case ASTORE:inputs[1]=stack[--d];inputs[0]=stack[--d];count=2;effect=1;break;
        case JZ:case WRITE:case EXIT:case RET:
            inputs[count++]=stack[--d];effect=x.op!=JZ;break;
        case JMP:break;
        case END_BODY:fail("SSA reachable end");break;
        default:fail("SSA unknown op");
        }
        if(effect)inputs[count++]=env[vars];
        v=ssa_node(b,j,type,ssa_ops[x.op],x.arg,inputs,count);
        if(x.op==STORE)env[x.arg]=v;
        if(push)stack[d++]=v;
        if(effect){unsigned e[]={env[vars],v};env[vars]=ssa_node(b,j,SSA_EFFECT,"effect",0,e,2);}
    }
    if(d)fail("SSA nonempty block stack");
    memcpy(q->out,env,sizeof(env));q->done=1;
}
static void ssa_body(const Ins *body,size_t count,size_t vars,size_t argc,const enum Type *types,unsigned function){
    ssa_workspace_begin(count);sn=0;sc=1;lu_count=0;
    leader[0]=1;
    for(size_t j=0;j<count;j++){
        enum Op op=body[j].op;
        if(op==JZ||op==JMP)leader[body[j].arg]=1;
        if((op==JZ||op==JMP||op==RET||op==EXIT||op==END_BODY)&&j+1<count)leader[j+1]=1;
    }
    for(size_t j=0;j<count;j++){
        if(leader[j]){if(sc>=ssa_bounds.blocks)fail("SSA block limit");if(sc>1)sb[sc-1].last=j;sb[sc++].first=j;}
        sl[j]=sc-1;
    }
    sb[sc-1].last=count;ssa_edge(0,1);
    for(unsigned b=1;b<sc;b++){
        Ins x=body[sb[b].last-1];
        if(x.op==JMP||x.op==JZ)ssa_edge(b,sl[x.arg]);
        if(x.op!=JMP&&x.op!=RET&&x.op!=EXIT&&x.op!=END_BODY){
            if(b+1>=sc){fail("SSA fallthrough");}
            ssa_edge(b,b+1);
        }
    }
    unsigned tail=1;sq[0]=0;sb[0].reachable=1;
    for(unsigned k=0;k<tail;k++){
        unsigned b=sq[k];for(size_t j=0;j<sb[b].ns;j++){
            unsigned to=(unsigned)sb[b].succ[j];sb[to].preds++;sb[to].sole=b;
            if(!sb[to].reachable){if(tail>=ssa_bounds.blocks)fail("SSA reach queue limit");sb[to].reachable=1;sq[tail++]=to;}
        }
    }
    fprintf(stderr,"{\"kind\":\"body\",\"function\":%u,\"locals\":%zu,\"argc\":%zu,\"ir_count\":%zu}\n",function,vars,argc,count);
    for(unsigned b=0;b<sc;b++)if(sb[b].reachable){
        fprintf(stderr,"{\"kind\":\"block\",\"id\":%u,\"first\":%zu,\"last\":%zu,\"preds\":%zu}\n",b,sb[b].first,sb[b].last,sb[b].preds);
        for(size_t j=0;j<sb[b].ns;j++)fprintf(stderr,"{\"kind\":\"edge\",\"from\":%u,\"to\":%zu}\n",b,sb[b].succ[j]);
    }
    for(size_t j=0;j<argc;j++)sb[0].out[j]=ssa_node(0,0,types[j],"param",j,NULL,0);
    sb[0].out[vars]=ssa_node(0,0,SSA_EFFECT,"entry_effect",0,NULL,0);sb[0].done=1;
    for(unsigned b=1;b<sc;b++)if(sb[b].reachable&&sb[b].preds>1){
        for(size_t j=0;j<=vars;j++)sb[b].in[j]=ssa_node(b,sb[b].first,j==vars?SSA_EFFECT:types[j],"phi",j,NULL,0);
    }
    /* Every single-predecessor chain reaches a preseeded join or root.
     * Worklist starts with all joins plus root; each block processed once. */
    tail=1;sq[0]=0;
    for(unsigned b=1;b<sc;b++)if(sb[b].reachable&&sb[b].preds>1){
        if(tail>=ssa_bounds.blocks)fail("SSA join queue limit");
        ssa_block(b,body,types,vars);sq[tail++]=b;
    }
    for(unsigned k=0;k<tail;k++){
        unsigned b=sq[k];for(size_t j=0;j<sb[b].ns;j++){
            unsigned to=(unsigned)sb[b].succ[j];if(sb[to].done)continue;
            if(sb[to].preds!=1)fail("SSA unseeded join");
            memcpy(sb[to].in,sb[b].out,sizeof(sb[to].in));
            if(tail>=ssa_bounds.blocks)fail("SSA work queue limit");
            ssa_block(to,body,types,vars);sq[tail++]=to;
        }
    }
    for(unsigned b=0;b<sc;b++)if(sb[b].reachable){
        if(!sb[b].done)fail("SSA unprocessed block");
        for(size_t k=0;k<sb[b].ns;k++){
            unsigned to=(unsigned)sb[b].succ[k];if(sb[to].preds<2)continue;
            for(size_t j=0;j<=vars;j++){
                unsigned phi=sb[to].in[j],v=sb[b].out[j];
                if(!v||sv[v].type!=sv[phi].type)fail("SSA phi type or undefined incoming");
                live_use(v,b,1);
                alloc_touch(v,b?(unsigned)(2*sb[b].last+1):0);
                fprintf(stderr,"{\"kind\":\"incoming\",\"phi\":%u,\"from\":%u,\"value\":%u}\n",phi,b,v);
            }
        }
    }
    if(dump_liveness)live_report();
    if(dump_allocation)(void)allocation_plan(1);
    fprintf(stderr,"{\"kind\":\"end_body\",\"blocks\":%u,\"values\":%u}\n",tail,sn);
    ssa_workspace_end();
}
static void ssa_dump_all(void){
    for(size_t f=0;f<nfunc;f++)ssa_body(funcs[f].body,funcs[f].count,funcs[f].nlocals,funcs[f].argc,funcs[f].types,(unsigned)f);
    ssa_body(main_ir,ni,nv,0,local_types,(unsigned)nfunc);
}

static void emit(unsigned v){
    if(n>=CMAX)fail("code limit");
    if(n==code_capacity){
        void *grown;size_t capacity;
        enum FirinBufferResult r=firin_buffer_reserve(code,code_capacity,n+1,CMAX,1,&grown,&capacity);
        if(r==FIRIN_BUFFER_OOM)fail("code allocation failed");
        if(r!=FIRIN_BUFFER_OK)fail("code limit");
        code=grown;code_capacity=capacity;
    }
    code[n++]=(unsigned char)v;
}
static void le(unsigned char *p,uint64_t v,size_t k){for(size_t i=0;i<k;i++){p[i]=(unsigned char)v;v>>=8;}}
static void imm(uint64_t v,size_t k){for(size_t i=0;i<k;i++){emit((unsigned)v);v>>=8;}}
#define OP(...) do{const unsigned char b[]={__VA_ARGS__};for(size_t z=0;z<sizeof(b);z++)emit(b[z]);}while(0)
static void rex(unsigned r,unsigned b){emit(0x48|((r>>3)<<2)|(b>>3));}
static void rr(unsigned op,unsigned dst,unsigned src_reg){rex(src_reg,dst);emit(op);emit(0xc0|((src_reg&7)<<3)|(dst&7));}
static void mov(unsigned dst,unsigned r){if(dst!=r)rr(0x89,dst,r);}
/* Canonical zero-extended unsigned representation. A 32-bit register
 * write clears the upper half on x86-64; smaller widths use a mask. */
static void normalize(unsigned r,enum Type t){
    if(t==U32){if(r>=8)emit(0x45);emit(0x89);emit(0xc0|((r&7)<<3)|(r&7));}
    else if(t==U8||t==U16){if(r>=8)emit(0x41);emit(0x81);emit(0xe0|(r&7));imm(t==U8?255:65535,4);}
}
static void constant(unsigned r,uint64_t v){if(v<=UINT32_MAX){if(r>=8)emit(0x41);emit(0xb8|(r&7));imm(v,4);}else{rex(0,r);emit(0xb8|(r&7));imm(v,8);}}
/* Hoist large loop literals into otherwise unused local registers. All local
 * registers survive syscalls; the pool is read-only and disjoint from locals. */
static void literal_to(unsigned r,uint64_t v){
    for(size_t i=0;i<np;i++)if(pooled[i]==v){mov(r,locals[nv+i]);return;}
    constant(r,v);
}
static void prepare_pool(void){
    np=0;if(!optimize)return;
    for(size_t i=0;i<ni && nv+np<VMAX;i++){
        if(ir[i].op!=ICON||ir[i].arg<=INT32_MAX)continue;
        int loop=0,seen=0;
        for(size_t j=i+1;j<ni;j++)if(ir[j].op==JMP&&ir[j].arg<=i){loop=1;break;}
        for(size_t j=0;j<np;j++)if(pooled[j]==ir[i].arg)seen=1;
        if(loop&&!seen)pooled[np++]=ir[i].arg;
    }
}
static void emit_pool(void){for(size_t i=0;i<np;i++)constant(locals[nv+i],pooled[i]);}
/* The bounded expression stack uses five registers, then fixed slots at rsp.
 * r11 is scratch only; syscalls clobber rcx/r11, so READ saves all live temps. */
/* Canonical rsp SIB operand, with smallest nonnegative displacement.
 * REX and operand width are unchanged; all offsets are frame-proven.
 * The old encoding remains available for exact ablation. */
static void stack_address(unsigned r,size_t disp){
    unsigned mode=0x80,bytes=4;
    if(optimize&&compact_mem&&disp<=127){mode=disp?0x40:0;bytes=disp?1:0;}
    emit(mode|((r&7)<<3)|4);emit(0x24);imm(disp,bytes);
}
static void stackmem(unsigned opcode,unsigned r,size_t disp){rex(r,4);emit(opcode);stack_address(r,disp);}
static void put(size_t d,unsigned r){if(d<5)mov(scratch[d],r);else stackmem(0x89,r,(d-5)*8);}
static unsigned get(size_t d,unsigned temp){if(d<5)return scratch[d];stackmem(0x8b,temp,(d-5)*8);return temp;}
static void jump(unsigned condition,size_t target){
    if(!offsets||target>ni)fail("branch fixup target");
    enum FirinBufferResult r=firin_branch_reserve(&fixes,&fix_capacity,nf,IMAX);
    if(r==FIRIN_BUFFER_OOM)fail("branch fixup allocation failed");
    if(r!=FIRIN_BUFFER_OK)fail("branch fixup limit");
    if(condition){emit(0x0f);emit(condition);}else emit(0xe9);
    fixes[nf++]=(FirinBranchFixup){n,target};imm(0,4);
}
static void syscall_io(unsigned writing,size_t d){
    /* Save live scratch registers in a disjoint reserved region. */
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x89,scratch[i],480+i*8);
    /* Same syscall number, fd, buffer, count, and exact return check.
     * No batching/retry: short reads/writes still exit 74, including
     * pipe/file/device errors. Shared cold error stub never returns. */
    if(optimize&&io_fast){
        if(writing){constant(0,1);OP(0x89,0xc7);}
        else OP(0x31,0xc0,0x31,0xff);
        OP(0x48,0x8d,0xb4,0x24);imm(520,4);constant(2,8);OP(0x0f,0x05);
        OP(0x48,0x83,0xf8,8,0x0f,0x85);
        if(nio_fail>=sizeof(io_fail_sites)/sizeof(*io_fail_sites))fail("I/O fixup limit");
        io_fail_sites[nio_fail++]=n;imm(0,4);
    }else{
        constant(0,writing?1:0);constant(7,writing?1:0);OP(0x48,0x8d,0xb4,0x24);imm(520,4);constant(2,8);OP(0x0f,0x05);
        OP(0x48,0x83,0xf8,8,0x74,12);constant(0,60);constant(7,74);OP(0x0f,0x05);
    }
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x8b,scratch[i],480+i*8);
}
/* If-convert a bounded pure assignment diamond. No read, write, division,
 * trapping arithmetic or other side effect is allowed in either arm. */
static int leaf(Ins x){return x.op==LOAD||x.op==ICON;}
static int pure(Ins x){return x.arg==U64&&(x.op==ADD||x.op==SUB||x.op==MUL||x.op==XOR);}
static void leaf_reg(Ins x,unsigned r){if(x.op==LOAD)mov(r,locals[x.arg]);else literal_to(r,x.arg);}
static void pure_reg(Ins x,unsigned l,unsigned r){if(x.op==MUL){rex(l,r);OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}else rr(x.op==ADD?0x01:x.op==SUB?0x29:0x31,l,r);}
static void return_rax(void){for(size_t j=0;j<nv+np;j++)stackmem(0x8b,locals[j],560+j*8);OP(0x48,0x81,0xc4);imm(CALLEE_FRAME,4);emit(0xc3);}
static int diamond(size_t i){
    if(i+13>=ni||!leaf(ir[i])||!leaf(ir[i+1])||ir[i+2].op<LT||ir[i+2].op>NE||ir[i+3].op!=JZ||ir[i+3].arg!=i+9||!leaf(ir[i+4])||!leaf(ir[i+5])||!pure(ir[i+6])||(ir[i+7].op!=STORE&&ir[i+7].op!=RET)||ir[i+8].op!=JMP||ir[i+8].arg!=i+13||!leaf(ir[i+9])||!leaf(ir[i+10])||!pure(ir[i+11])||ir[i+12].op!=ir[i+7].op||ir[i+7].arg!=ir[i+12].arg)return 0;
    for(size_t k=0;k<ni;k++)if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>i&&ir[k].arg<i+13&&k!=i+3)return 0;
    leaf_reg(ir[i+4],0);leaf_reg(ir[i+5],1);pure_reg(ir[i+6],0,1);
    leaf_reg(ir[i+9],2);leaf_reg(ir[i+10],1);pure_reg(ir[i+11],2,1);
    leaf_reg(ir[i],6);leaf_reg(ir[i+1],7);rr(0x39,6,7);
    /* select false result in rdx when condition is false */
    rex(0,2);OP(0x0f);emit(ir[i+2].op==LT?0x43:ir[i+2].op==EQ?0x45:0x44);emit(0xc2);
    if(ir[i+7].op==RET)return_rax();else mov(locals[ir[i+7].arg],0);return 1;
}
/* Modulo uses exact u64 arithmetic. Zero divisor exits 75. Hardware div is
 * the baseline; constant divisors use powers of two or a floor reciprocal.
 * q=high(x*floor(2^64/m)) is floor(x/m) or one smaller, so r=x-q*m
 * is exact after at most one conditional subtraction. No trapping op is
 * speculated by if-conversion. */
static void save_live(size_t d){for(size_t i=0;i<d&&i<5;i++)stackmem(0x89,scratch[i],480+i*8);}
static void restore_live(size_t d){for(size_t i=0;i<d&&i<5;i++)stackmem(0x8b,scratch[i],480+i*8);}
static void mod_zero(void){constant(0,60);constant(7,75);OP(0x0f,0x05);}
static void emit_remainder(size_t d){
    save_live(d);mov(11,get(d+1,11));mov(0,get(d,0));
    rr(0x85,11,11);OP(0x75,12);mod_zero();
    OP(0x31,0xd2,0x49,0xf7,0xf3);mov(11,2);
    restore_live(d);put(d,11);
}
/* The declaration prefix initializes each local exactly once. Accept a
 * recurrence only if every later store to that local matches the same
 * modulo invariant, including stores in branches. No aliases exist in v2.
 * No assumptions about the loop count or runtime inputs are made. */
static void prove_bounds(void){
    if(!optimize)return;
    for(size_t v=0;v<nv;v++){
        uint64_t init=0,modulus=0;size_t stores=0;int ok=1;
        for(size_t i=0;i<ni;i++)if(ir[i].op==STORE&&ir[i].arg==v){
            if(!stores++) {if(!i||ir[i-1].op!=ICON||(i>1&&ir[i-2].op!=STORE)){ok=0;break;}init=ir[i-1].arg;continue;}
            if(i<7||ir[i-7].op!=LOAD||ir[i-7].arg!=v||ir[i-6].op!=ICON||ir[i-5].op!=MUL||ir[i-4].op!=ICON||ir[i-3].op!=ADD||ir[i-2].op!=ICON||ir[i-1].op!=MOD){ok=0;break;}
            uint64_t a=ir[i-6].arg,b=ir[i-4].arg,m=ir[i-2].arg;
            if(m<2||m>INT32_MAX||init>=m||(modulus&&modulus!=m)||b>INT32_MAX||a>(INT32_MAX-b)/(m-1)){ok=0;break;}
            modulus=m;
        }
        if(!ok||stores<2)continue;
        for(size_t i=7;i<ni;i++)if(ir[i].op==STORE&&ir[i].arg==v&&ir[i-1].op==MOD&&ir[i-2].op==ICON&&ir[i-2].arg==modulus){
            legacy.mod_bound[i-2]=(modulus-1)*ir[i-6].arg+ir[i-4].arg+1; /* zero denotes absent */
        }
    }
}
/* For 0<=x<=bound, q=floor(x*M/2^k) is exact if M=ceil(2^k/m),
 * bound*(M*m-2^k)<2^k and the product fits u64. Search small positive
 * multipliers; otherwise use the full-width remainder below. */
static int bounded_remainder(size_t d,uint64_t m,uint64_t bound){
    if(!m||(m&(m-1))==0||m>INT32_MAX||bound>INT32_MAX)return 0;
    uint64_t magic=0;unsigned shift=0;
    for(unsigned k=1;k<64;k++){
        uint64_t scale=UINT64_C(1)<<k, candidate=scale/m+(scale%m!=0);
        uint64_t delta=scale%m?m-scale%m:0;
        if(candidate<=INT32_MAX && bound*delta<scale && (!bound||candidate<=UINT64_MAX/bound)){magic=candidate;shift=k;break;}
    }
    if(!magic)return 0;
    save_live(d);mov(11,get(d,11));mov(0,11);
    OP(0x48,0x69,0xc0);imm(magic,4);OP(0x48,0xc1,0xe8);emit(shift);
    OP(0x48,0x69,0xc0);imm(m,4);rr(0x29,11,0);
    restore_live(d);put(d,11);return 1;
}
/* Compile-time exact unsigned reciprocal, no floating point and no
 * 128-bit compiler extension. For scale S=2^(64+k), M=ceil(S/m),
 * error e=M*m-S <= 2^k ensures x*e<S for every u64 x, hence
 * floor(x*M/S)=floor(x/m), even at the highest remainder m-1.
 * Double the quotient/remainder of S/m without overflow; if no
 * fitting multiplier is proved, leave the existing lowering intact.
 * Positive divisors <= INT32_MAX permit signed immediate IMUL.
 * This is an opt-in candidate, not a microarchitectural speed proof. */
static int exact_reciprocal(uint64_t m,uint64_t *magic,unsigned *shift){
    if(m<3||m>INT32_MAX||(m&(m-1))==0)return 0;
    uint64_t q=UINT64_MAX/m,r=UINT64_MAX%m+1;
    if(r==m){q++;r=0;}
    for(unsigned k=0;k<31;k++){
        uint64_t e=r?m-r:0;
        if(q<UINT64_MAX&&e<=(UINT64_C(1)<<k)){
            *magic=q+(r!=0);*shift=k;return 1;
        }
        if(q>UINT64_MAX/2)break;
        q*=2;r*=2;
        if(r>=m){q++;r-=m;}
    }
    return 0;
}
static int remainder_magic(size_t d,uint64_t m){
    uint64_t magic;unsigned shift;
    if(!optimize||!strength_reduce||!magic_rem||!exact_reciprocal(m,&magic,&shift))return 0;
    save_live(d);mov(11,get(d,11));mov(0,11);
    constant(1,magic);OP(0x48,0xf7,0xe1); /* high product in rdx */
    if(shift){OP(0x48,0xc1,0xea);emit(shift);}
    if(m==3||m==5||m==9){
        unsigned scale=m==3?1:m==5?2:3;
        OP(0x48,0x8d,0x14);emit((scale<<6)|0x12); /* lea rdx,[rdx+rdx*scale] */
    }else{
        int small=m<=127;OP(0x48);emit(small?0x6b:0x69);emit(0xd2);imm(m,small?1:4);
    }
    rr(0x29,11,2);restore_live(d);put(d,11);return 1;
}
static void remainder_constant(size_t d,uint64_t m){
    if(remainder_magic(d,m))return;
    if(!m){mod_zero();return;}
    if((m&(m-1))==0){unsigned r=get(d,11);uint64_t mask=m-1;
        if(mask<=INT32_MAX){rex(0,r);emit(0x81);emit(0xe0|(r&7));imm(mask,4);}
        else {save_live(d);mov(11,r);constant(0,mask);rr(0x21,11,0);restore_live(d);r=11;}
        put(d,r);return;
    }
    save_live(d);mov(11,get(d,11));mov(0,11);
    uint64_t reciprocal=UINT64_MAX/m+(UINT64_MAX%m==m-1);
    constant(1,reciprocal);OP(0x48,0xf7,0xe1); /* mul rcx -> rdx:rax */
    constant(1,m);OP(0x48,0x0f,0xaf,0xd1); /* imul rdx,rcx */
    rr(0x29,11,2);mov(2,11);rr(0x29,2,1);
    OP(0x4c,0x0f,0x43,0xda); /* cmovae r11,rdx */
    restore_live(d);put(d,11);
}
/* Private ABI: args in caller frame slots [rsp+528..559], return rax.
 * Local and pooled registers are preserved; callee may clobber scratch regs.
 * Nested argument expressions execute before the call; call graph is acyclic.
 * Frame/spill offsets are disjoint. This is NOT a public platform ABI. */
static void emit_binary(enum Op op,size_t d){
    unsigned r=get(d+1,11),l;int spilled=d>=5;
    if(spilled){stackmem(0x89,0,472);l=get(d,0);}else l=scratch[d];
    pure_reg((Ins){op,0,0},l,r);
    if(spilled){put(d,l);stackmem(0x8b,0,472);}
}
static int simple_leaf(const Function *fn){
    return fn->result==U64&&fn->argc==2&&fn->types[0]==U64&&fn->types[1]==U64&&fn->count==5&&fn->body[4].op==END_BODY&&fn->body[3].op==RET&&fn->body[0].op==LOAD&&fn->body[0].arg==0&&fn->body[1].op==LOAD&&fn->body[1].arg==1&&pure(fn->body[2]);
}
/* Match only an entire two-parameter, declaration-free return diamond.
 * All operands refer to original arguments or constants; both arms are
 * total wrapping arithmetic. No calls, I/O, modulo, or mutation. */
static int return_leaf(const Function *fn){
    const Ins *b=fn->body;
    return fn->result==U64&&fn->argc==2&&fn->types[0]==U64&&fn->types[1]==U64&&fn->nlocals==2&&fn->prefix==0&&fn->count==14&&
        leaf(b[0])&&leaf(b[1])&&b[2].op>=LT&&b[2].op<=NE&&b[3].op==JZ&&b[3].arg==9&&
        leaf(b[4])&&leaf(b[5])&&pure(b[6])&&b[7].op==RET&&b[8].op==JMP&&b[8].arg==13&&
        leaf(b[9])&&leaf(b[10])&&pure(b[11])&&b[12].op==RET&&b[13].op==END_BODY;
}
static unsigned argument_leaf(Ins x,unsigned temp){
    if(x.op==LOAD)return x.arg==0?0:1;
    literal_to(temp,x.arg);return temp;
}
/* Arguments already occupy rax/rcx. Only caller scratch registers are
 * clobbered; both results are computed before the condition flags. */
static void emit_return_leaf(const Function *fn){
    const Ins *b=fn->body;
    mov(2,argument_leaf(b[4],2));pure_reg(b[6],2,argument_leaf(b[5],6));
    mov(7,argument_leaf(b[9],7));pure_reg(b[11],7,argument_leaf(b[10],11));
    unsigned cc=b[2].op==LT?0x43:b[2].op==EQ?0x45:0x44;
    if(b[2].op==LT&&b[1].op==ICON&&b[1].arg==(UINT64_C(1)<<63)){
        unsigned r=argument_leaf(b[0],6);rr(0x85,r,r);cc=0x48; /* sign bit */
    }else{
        unsigned l=argument_leaf(b[0],6),r=argument_leaf(b[1],11);rr(0x39,l,r);
    }
    rex(2,7);OP(0x0f);emit(cc);emit(0xc0|(2<<3)|7);mov(0,2);
}
static void call_fixup(size_t f,int fast){
    if(f>=nfunc)fail("call fixup target");
    enum FirinBufferResult r=firin_call_reserve(&calls,&call_capacity,ncalls,IMAX);
    if(r==FIRIN_BUFFER_OOM)fail("call fixup allocation failed");
    if(r!=FIRIN_BUFFER_OK)fail("call fixup limit");
    emit(0xe8);calls[ncalls++]=(FirinCallFixup){n,f,fast};imm(0,4);
}
static void emit_call(size_t f,size_t base){
    Function *fn=&funcs[f];
    if(optimize&&inline_calls&&ipa_v97&&v97_summary[f].valid){
        V97Affine a=v97_summary[f];unsigned terms=0,which=0;
        for(unsigned k=0;k<fn->argc;k++)if(a.c[k]){terms++;which=k;}
        if(!terms){
            constant(11,a.bias);put(base,11);v97_direct_calls++;return;
        }
        if(terms==1&&a.c[which]==1&&!a.bias){
            unsigned reg=get(base+which,11);put(base,reg);v97_direct_calls++;return;
        }
    }
    if(optimize&&base==0&&return_leaf(fn)){
        if(inline_calls)emit_return_leaf(fn);else call_fixup(f,1);
        return;
    }
    if(optimize&&simple_leaf(fn)){
        if(inline_calls){emit_binary(fn->body[2].op,base);return;}
        /* At depth zero the evaluated arguments already occupy rax,rcx.
         * Fast ABI preserves all local registers and returns in rax. */
        if(base==0){call_fixup(f,1);return;}
    }
    save_live(base);
    for(size_t j=0;j<fn->argc;j++)stackmem(0x89,get(base+j,11),ARG_BASE+j*8);
    call_fixup(f,0);
    mov(11,0);restore_live(base);put(base,11);
}
/* Each callee preserves all of its used local registers. Outgoing arguments,
 * spills, saved expression registers and saved locals occupy disjoint slots. */
/* Affine loop composition in Z/(2^width). Match only an entire verified
 * loop with an independent u64 counter and invariant local bound, one
 * unsigned state update x <- a*x+b (or subtraction), and counter += 1.
 * No effects, traps, aliasing or incoming edges to interior instructions.
 * The initial i<n guard preserves zero-trip loops. n-i cannot overflow.
 * Low-width truncation can be deferred because projection mod 2^w is a
 * ring homomorphism. Compute F^(n-i) by squaring: F^2=(a*a,a*b+b).
 * General runtime input; no workload-specific constants. */
static uint64_t width_mask(enum Type t){
    return t==U8?UINT64_C(255):t==U16?UINT64_C(65535):t==U32?UINT64_C(4294967295):UINT64_MAX;
}
static int affine_constant(size_t *p,size_t end,uint64_t *value,enum Type *t){
    if(*p>=end||ir[*p].op!=ICON)return 0;
    *value=ir[(*p)++].arg;*t=U64;
    if(*p<end&&ir[*p].op==CAST){
        *t=(enum Type)ir[(*p)++].arg;
        if(!unsigned_type(*t))return 0;
        *value&=width_mask(*t);
    }
    return 1;
}
static void multiply_reg(unsigned dst,unsigned src_reg){
    rex(dst,src_reg);OP(0x0f,0xaf);emit(0xc0|((dst&7)<<3)|(src_reg&7));
}
static size_t near_cond(unsigned op){OP(0x0f);emit(op);size_t at=n;imm(0,4);return at;}
static void patch_near(size_t at,size_t dest){if(!firin_rel32(code,n,at,dest))fail("invalid rel32 fixup");}
/* Summation of an affine function of the loop counter in Z/(2^64).
 * Match x <- x +/- i[*literal] [ +/- literal]. No division in source or
 * observable intermediate state. For k=n-i>0:
 * sum_{j=i}^{n-1} j = k*i + (k>>1)*((k-1)|1).
 * Divide before multiplying, so no lost high bit on wrapping overflow. */
static int counter_sum(size_t p,size_t tail,size_t counter,size_t state,uint64_t *scale,uint64_t *bias){
    if(p>=tail||ir[p].op!=LOAD||ir[p++].arg!=counter)return 0;
    *scale=1;*bias=0;
    if(p<tail&&ir[p].op==ICON){
        uint64_t c;enum Type t;
        if(!affine_constant(&p,tail,&c,&t)||t!=U64||p>=tail||ir[p].op!=MUL||ir[p++].arg!=U64)return 0;
        *scale=c;
    }
    if(p>=tail||ir[p].arg!=U64||(ir[p].op!=ADD&&ir[p].op!=SUB))return 0;
    if(ir[p++].op==SUB)*scale=UINT64_C(0)-*scale;
    if(p<tail&&ir[p].op==ICON){
        uint64_t c;enum Type t;
        if(!affine_constant(&p,tail,&c,&t)||t!=U64||p>=tail||ir[p].arg!=U64||(ir[p].op!=ADD&&ir[p].op!=SUB))return 0;
        *bias=ir[p++].op==ADD?c:UINT64_C(0)-c;
    }
    return p+1==tail&&ir[p].op==STORE&&ir[p].arg==state;
}
static void emit_counter_sum(unsigned ic,unsigned nb,unsigned x,size_t end,uint64_t scale,uint64_t bias){
    rr(0x39,ic,nb);jump(0x83,end);
    mov(2,nb);rr(0x29,2,ic); /* k */
    mov(0,2);OP(0x48,0xd1,0xe8); /* k>>1 */
    mov(1,2);OP(0x48,0x83,0xe9,0x01,0x48,0x83,0xc9,0x01); /* (k-1)|1 */
    multiply_reg(0,1);
    mov(1,2);multiply_reg(1,ic);rr(0x01,0,1);
    if(scale!=1){constant(1,scale);multiply_reg(0,1);}
    if(bias){constant(1,bias);multiply_reg(1,2);rr(0x01,0,1);}
    rr(0x01,x,0);mov(ic,nb);
}
static size_t affine_loop(size_t i){
    if(i+4>=ni||ir[i].op!=LOAD||ir[i+1].op!=LOAD||ir[i+2].op!=LT||ir[i+3].op!=JZ)return 0;
    size_t counter=ir[i].arg,bound=ir[i+1].arg,end=ir[i+3].arg;
    if(counter==bound||end>=ni||end<=i||end-i<13)return 0;
    size_t tail=end-5;
    if(tail<=i+4||ir[tail].op!=LOAD||ir[tail].arg!=counter||
       ir[tail+1].op!=ICON||ir[tail+1].arg!=1||
       ir[tail+2].op!=ADD||ir[tail+2].arg!=U64||
       ir[tail+3].op!=STORE||ir[tail+3].arg!=counter||
       ir[tail+4].op!=JMP||ir[tail+4].arg!=i)return 0;
    size_t p=i+4;
    if(ir[p].op!=LOAD)return 0;
    size_t state=ir[p++].arg;
    if(state==counter||state==bound)return 0;
    for(size_t k=0;k<ni;k++)if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>i&&ir[k].arg<end)return 0;
    unsigned ic=locals[counter],nb=locals[bound],x=locals[state];
    uint64_t scale,bias;
    if(counter_sum(p,tail,counter,state,&scale,&bias)){
        emit_counter_sum(ic,nb,x,end,scale,bias);return end-i;
    }
    enum Type t;uint64_t c,a=1,b=0;
    if(!affine_constant(&p,tail,&c,&t)||p>=tail)return 0;
    Ins op=ir[p++];
    if(op.arg!=(uint64_t)t)return 0;
    if(op.op==MUL){
        a=c;
        if(p<tail&&ir[p].op==ICON){
            enum Type t2;
            if(!affine_constant(&p,tail,&c,&t2)||t2!=t||p>=tail)return 0;
            op=ir[p++];
            if(op.arg!=(uint64_t)t||(op.op!=ADD&&op.op!=SUB))return 0;
            b=op.op==ADD?c:UINT64_C(0)-c;
        }
    }else if(op.op==ADD||op.op==SUB)b=op.op==ADD?c:UINT64_C(0)-c;
    else return 0;
    if(p+1!=tail||ir[p].op!=STORE||ir[p].arg!=state)return 0;
    /* Degenerate affine maps need no repeated squaring. Canonicalize the
     * coefficients in the verified unsigned ring before specializing. */
    a&=width_mask(t);b&=width_mask(t);
    rr(0x39,ic,nb);jump(0x83,end);
    if(a==0){constant(x,b);mov(ic,nb);return end-i;}
    mov(2,nb);rr(0x29,2,ic);
    if(a==1){if(b){constant(0,b);multiply_reg(2,0);rr(0x01,x,2);normalize(x,t);}mov(ic,nb);return end-i;}
    constant(0,a);constant(1,b);
    size_t loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4); /* test rdx,1 */
    size_t skip=near_cond(0x84);
    multiply_reg(x,0);rr(0x01,x,1);
    patch_near(skip,n);
    mov(11,1);multiply_reg(1,0);rr(0x01,1,11);
    multiply_reg(0,0);
    OP(0x48,0xd1,0xea); /* shr rdx,1 */
    size_t repeat=near_cond(0x85);patch_near(repeat,loop);
    normalize(x,t);mov(ic,nb);
    return end-i;
}
/* Main-only fixed-size arrays. Elements live above the private ABI frame.
 * No references or aliases can escape. Bounds checks occur after index
 * evaluation (and value evaluation for stores). A failed access exits 76. */
static void prove_array_indices(void){
    memset(legacy.proven_index,0,legacy.count*sizeof(*legacy.proven_index));
    if(!optimize||!narr)return;
    for(size_t i=prefix;i+4<ni;i++){
        if(ir[i].op!=LOAD||ir[i+1].op!=ICON||ir[i+2].op!=LT||ir[i+3].op!=JZ)continue;
        size_t v=ir[i].arg,end=ir[i+3].arg;uint64_t limit=ir[i+1].arg;
        if(end<=i+4||end>=ni||ir[end-1].op!=JMP||ir[end-1].arg!=i)continue;
        int safe=1;
        for(size_t k=0;k<ni;k++)if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>i&&ir[k].arg<end){safe=0;break;}
        if(!safe)continue;
        /* Prove that the guard's index is unchanged before each access.
         * For this bounded straight-line body, a first write kills the fact. */
        size_t d=0;unsigned char exact[SMAX]={0};
        for(size_t k=i+4;k<end;k++){
            Ins op=ir[k];
            if(op.op==STORE&&op.arg==v)break;
            /* Only track exact copies of the guard index, not arithmetic
             * derived from it. The verifier bounds and types this stack. */
            switch(op.op){
            case LOAD:case ICON:case BCON:case READ:exact[d++]=(op.op==LOAD&&op.arg==v);break;
            case ALOAD:if(exact[d-1]&&limit<=arrays[op.arg].length)legacy.proven_index[k]=1;exact[d-1]=0;break;
            case ASTORE:if(exact[0]&&limit<=arrays[op.arg].length)legacy.proven_index[k]=1;d=0;break;
            case CAST:case SHL64:case SHR64:exact[d-1]=0;break;
            case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:--d;exact[d-1]=0;break;
            case CALL:d-=funcs[op.arg].argc;exact[d++]=0;break;
            case STORE:case WRITE:case JZ:case EXIT:case RET:d=0;break;
            case JMP:case END_BODY:break;
            }
        }
    }
}
static void array_guard(unsigned index,size_t a){
    rex(0,index);emit(0x81);emit(0xf8|(index&7));imm(arrays[a].length,4);
    OP(0x72,12);constant(0,60);constant(7,76);OP(0x0f,0x05);
}
static void arraymem(unsigned opcode,unsigned reg,unsigned index,size_t a){
    emit(0x48|((reg>>3)<<2)|((index>>3)<<1));emit(opcode);
    emit(0x84|((reg&7)<<3));emit(0xc4|((index&7)<<3));imm(arrays[a].offset,4);
}
/* Bounded SSE2 map/reduction. No CPUID needed on x86-64: SSE2 is
 * architectural baseline. Unaligned 128-bit memory operations, four
 * independent wrapping accumulators, and an exact scalar tail. */
static void xmm_rr(unsigned op,unsigned dst,unsigned src_reg){
    OP(0x66,0x0f);emit(op);emit(0xc0|(dst<<3)|src_reg);
}
static void xmm_copy(unsigned dst,unsigned src_reg){xmm_rr(0x6f,dst,src_reg);}
static void xmm_shift(unsigned reg,unsigned amount){OP(0x66,0x0f,0x73);emit(0xf0|reg);emit(amount);}
static void xmm_from_gpr(unsigned dst,unsigned r){emit(0x66);rex(dst,r);OP(0x0f,0x6e);emit(0xc0|(dst<<3)|(r&7));}
static void gpr_from_xmm(unsigned dst,unsigned r){emit(0x66);rex(r,dst);OP(0x0f,0x7e);emit(0xc0|(r<<3)|(dst&7));}
static void xmm_splat(unsigned dst,unsigned r){xmm_from_gpr(dst,r);OP(0x66,0x0f,0x70);emit(0xc0|(dst<<3)|dst);emit(0x44);}
static void xmm_mem(unsigned op,unsigned reg,unsigned index,size_t disp){
    emit(0xf3);if(index>=8)emit(0x42);OP(0x0f);emit(op);
    emit(0x84|(reg<<3));emit(0xc4|((index&7)<<3));imm(disp,4);
}
static void cmp_imm(unsigned r,uint64_t v){rex(0,r);emit(0x81);emit(0xf8|(r&7));imm(v,4);}
static void add_imm(unsigned r,uint64_t v){rex(0,r);emit(0x81);emit(0xc0|(r&7));imm(v,4);}
static int match_ir(size_t *p,size_t end,enum Op op,uint64_t arg){
    if(*p>=end||ir[*p].op!=op||ir[*p].arg!=arg)return 0;
    ++*p;return 1;
}
static int read_ir(size_t *p,size_t end,enum Op op,uint64_t *arg){
    if(*p>=end||ir[*p].op!=op)return 0;
    *arg=ir[(*p)++].arg;return 1;
}
/* AVX2 is optional. The feature word is outside arrays and ABI slots.
 * Probe once at entry, before any source local is initialized (CPUID
 * clobbers RBX). XGETBV is legal only after OSXSAVE has been established. */
static size_t feature_offset(void){return FRAME+(virtual_main?0:elements*8);}
static void detect_avx2(void){
    size_t fail_at[4],count=0;
    constant(0,0);stackmem(0x89,0,feature_offset());
    OP(0x0f,0xa2,0x83,0xf8,0x07);fail_at[count++]=near_cond(0x82);
    constant(0,1);OP(0x0f,0xa2,0x81,0xe1);imm(0x1c000000,4);
    OP(0x81,0xf9);imm(0x1c000000,4);fail_at[count++]=near_cond(0x85);
    OP(0x31,0xc9,0x0f,0x01,0xd0,0x83,0xe0,0x06,0x83,0xf8,0x06);fail_at[count++]=near_cond(0x85);
    constant(0,7);OP(0x31,0xc9,0x0f,0xa2,0xf7,0xc3);imm(32,4);fail_at[count++]=near_cond(0x84);
    constant(0,1);stackmem(0x89,0,feature_offset());
    if(avx512){
        /* EBX from CPUID.7.0 remains live after setting AVX2 flag.
         * Require AVX512F and OS state for opmask, ZMM_Hi256, Hi16_ZMM
         * as well as the previously verified XMM/YMM bits. */
        OP(0xf7,0xc3);imm(1u<<16,4);size_t unsupported=near_cond(0x84);
        OP(0x31,0xc9,0x0f,0x01,0xd0,0x25);imm(0xe6,4);
        OP(0x3d);imm(0xe6,4);size_t bad_state=near_cond(0x85);
        OP(0xc6,0x84,0x24);imm(feature_offset()+1,4);emit(1);
        patch_near(unsupported,n);patch_near(bad_state,n);
    }
    for(size_t j=0;j<count;j++)patch_near(fail_at[j],n);
}
/* Three-byte VEX, registers 0..7, 256-bit lanes. Reserved vvvv is
 * encoded by passing zero (inverted field = 1111). */
static void vex(unsigned map,unsigned pp,unsigned src1,unsigned index){
    /* R'=1, X'=!index.high, B'=1 (RSP base or low register). */
    OP(0xc4);emit(0xa0|(index<8?0x40:0)|map);
    emit(((15-src1)<<3)|4|pp);
}
static void ymm_rr(unsigned op,unsigned dst,unsigned a,unsigned b){
    vex(1,1,a,0);emit(op);emit(0xc0|(dst<<3)|b);
}
static void ymm_shift(unsigned dst,unsigned src_reg,unsigned shift){
    vex(1,1,dst,0);emit(0x73);emit(0xf0|src_reg);emit(shift);
}
static void ymm_mem(unsigned op,unsigned reg,unsigned index,size_t disp){
    vex(1,2,0,index);emit(op);emit(0x84|(reg<<3));emit(0xc4|((index&7)<<3));imm(disp,4);
}
static void emit_avx2_loop(unsigned ic,unsigned sum_reg,size_t a,uint64_t bound,int map,int bias_local,uint64_t bias,int subtract,unsigned bits,const unsigned *shifts){
    /* No AVX instruction can execute until both feature and trip checks pass. */
    OP(0x80,0xbc,0x24);imm(feature_offset(),4);emit(0);size_t unsupported=near_cond(0x84);
    cmp_imm(ic,bound-16);size_t too_short=near_cond(0x87);
    if(map){
        if(bias_local)mov(2,locals[bias]);else constant(2,bias);
        xmm_from_gpr(2,2);vex(2,1,0,0);OP(0x59,0xd2); /* vpbroadcastq ymm2,xmm2 */
    }
    for(unsigned k=3;k<=6;k++)ymm_rr(0xef,k,k,k);
    size_t vec=n;
    for(unsigned k=0;k<4;k++){
        size_t disp=arrays[a].offset+32*k;
        ymm_mem(0x6f,0,ic,disp);
        if(map){
            if(!bits)ymm_rr(0xef,0,0,0);
            else if(bits==1){if(shifts[0])ymm_shift(0,0,shifts[0]);}
            else{ymm_shift(1,0,shifts[1]);if(shifts[0])ymm_shift(0,0,shifts[0]);ymm_rr(0xd4,0,0,1);}
            if(bias_local||bias)ymm_rr(subtract?0xfb:0xd4,0,0,2);
            ymm_mem(0x7f,0,ic,disp);
        }
        ymm_rr(0xd4,3+k,3+k,0);
    }
    add_imm(ic,16);cmp_imm(ic,bound-16);size_t again=near_cond(0x86);patch_near(again,vec);
    ymm_rr(0xd4,3,3,4);ymm_rr(0xd4,5,5,6);ymm_rr(0xd4,3,3,5);
    vex(3,1,0,0);OP(0x39,0xd8,0x01); /* vextracti128 xmm0,ymm3,1 */
    OP(0xc5,0xf8,0x77); /* vzeroupper before legacy SSE2 */
    xmm_rr(0xd4,3,0);xmm_copy(0,3);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(0xd4,3,0);
    gpr_from_xmm(0,3);rr(0x01,sum_reg,0);
    patch_near(unsupported,n);patch_near(too_short,n);
}
/* EVEX.W1, 512-bit lanes, low ZMM register set, no masks/broadcast.
 * Always use disp32, avoiding EVEX compressed disp8 scaling. */
static void evex(unsigned map,unsigned pp,unsigned src1,unsigned index){
    OP(0x62);emit(0xb0|(index<8?0x40:0)|map);
    emit(0x84|((15-src1)<<3)|pp);emit(0x48);
}
static void zmm_rr(unsigned op,unsigned dst,unsigned a,unsigned b){
    evex(1,1,a,0);emit(op);emit(0xc0|(dst<<3)|b);
}
static void zmm_shift(unsigned dst,unsigned src_reg,unsigned shift){
    evex(1,1,dst,0);emit(0x73);emit(0xf0|src_reg);emit(shift);
}
static void zmm_mem(unsigned op,unsigned reg,unsigned index,size_t disp){
    evex(1,2,0,index);emit(op);emit(0x84|(reg<<3));emit(0xc4|((index&7)<<3));imm(disp,4);
}
static void emit_avx512_loop(unsigned ic,unsigned sum_reg,size_t a,uint64_t bound,int map,int bias_local,uint64_t bias,int subtract,unsigned bits,const unsigned *shifts){
    /* Both bytes must be set. This also preserves the inherited
     * simulated AVX2-negative test, which clears the first byte. */
    OP(0x66,0x81,0xbc,0x24);imm(feature_offset(),4);imm(0x0101,2);
    size_t unsupported=near_cond(0x85);
    cmp_imm(ic,bound-32);size_t too_short=near_cond(0x87);
    if(map){
        if(bias_local)mov(2,locals[bias]);else constant(2,bias);
        evex(2,1,0,0);OP(0x7c,0xd2);
    }
    for(unsigned k=3;k<=6;k++)zmm_rr(0xef,k,k,k);
    size_t vec=n;
    for(unsigned k=0;k<4;k++){
        size_t disp=arrays[a].offset+64*k;
        zmm_mem(0x6f,0,ic,disp);
        if(map){
            if(!bits)zmm_rr(0xef,0,0,0);
            else if(bits==1){if(shifts[0])zmm_shift(0,0,shifts[0]);}
            else{zmm_shift(1,0,shifts[1]);if(shifts[0])zmm_shift(0,0,shifts[0]);zmm_rr(0xd4,0,0,1);}
            if(bias_local||bias)zmm_rr(subtract?0xfb:0xd4,0,0,2);
            zmm_mem(0x7f,0,ic,disp);
        }
        zmm_rr(0xd4,3+k,3+k,0);
    }
    add_imm(ic,32);cmp_imm(ic,bound-32);size_t again=near_cond(0x86);patch_near(again,vec);
    zmm_rr(0xd4,3,3,4);zmm_rr(0xd4,5,5,6);zmm_rr(0xd4,3,3,5);
    evex(3,1,0,0);OP(0x3b,0xd8,0x01); /* vextracti64x4 */
    ymm_rr(0xd4,3,3,0);
    vex(3,1,0,0);OP(0x39,0xd8,0x01);
    OP(0xc5,0xf8,0x77);
    xmm_rr(0xd4,3,0);xmm_copy(0,3);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(0xd4,3,0);
    gpr_from_xmm(0,3);rr(0x01,sum_reg,0);
    patch_near(unsupported,n);patch_near(too_short,n);
}
static size_t vector_loop(size_t i){
    size_t p=i;uint64_t idx,bound,end64,a=0,total,bias=0,mul=1;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,ICON,&bound)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end>=ni||end<=p||bound<8||bound>ELEMENTMAX)return 0;
    size_t body=p;int map=0,bias_local=0,subtract=0;
    /* Optional complete in-place map: a[i] = a[i]*literal +/- invariant.
     * Accept only multipliers with at most two set bits (SSE2 shift/add).
     * A map without reduction is deliberately left to the scalar path. */
    if(match_ir(&p,end,LOAD,idx)&&match_ir(&p,end,LOAD,idx)&&read_ir(&p,end,ALOAD,&a)){
        map=1;
        if(p+1<end&&ir[p].op==ICON&&ir[p+1].op==MUL){
            mul=ir[p].arg;p++;
            if(!match_ir(&p,end,MUL,U64))return 0;
        }
        if(p+1<end&&(ir[p].op==LOAD||ir[p].op==ICON)&&(ir[p+1].op==ADD||ir[p+1].op==SUB)){
            bias_local=ir[p].op==LOAD;bias=ir[p++].arg;subtract=ir[p].op==SUB;
            if(ir[p++].arg!=U64)return 0;
        }
        if(!match_ir(&p,end,ASTORE,a))return 0;
    }else p=body;
    uint64_t read_array;
    if(!read_ir(&p,end,LOAD,&total)||!match_ir(&p,end,LOAD,idx)||!read_ir(&p,end,ALOAD,&read_array)||
       !match_ir(&p,end,ADD,U64)||!match_ir(&p,end,STORE,total)||
       !match_ir(&p,end,LOAD,idx)||!match_ir(&p,end,ICON,1)||!match_ir(&p,end,ADD,U64)||
       !match_ir(&p,end,STORE,idx)||!match_ir(&p,end,JMP,i)||p!=end)return 0;
    if(map&&a!=read_array)return 0;
    a=read_array;
    if(a>=narr||bound>arrays[a].length||idx==total||(bias_local&&(bias==idx||bias==total)))return 0;
    unsigned shifts[2]={0,0},bits=0;
    for(unsigned k=0;k<64;k++)if((mul>>k)&1){if(bits==2)return 0;shifts[bits++]=k;}
    for(size_t k=0;k<ni;k++)if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>i&&ir[k].arg<end)return 0;
    unsigned ic=locals[idx],sum_reg=locals[total];
    /* Initial guard and chunk guard use unsigned comparisons; bound is
     * small and literal, so neither the chunk nor tail can wrap the index. */
    cmp_imm(ic,bound);jump(0x83,end);
    if(avx512&&avx2&&bound>=32){emit_avx512_loop(ic,sum_reg,a,bound,map,bias_local,bias,subtract,bits,shifts);cmp_imm(ic,bound);jump(0x83,end);}
    if(avx2&&bound>=16){emit_avx2_loop(ic,sum_reg,a,bound,map,bias_local,bias,subtract,bits,shifts);cmp_imm(ic,bound);jump(0x83,end);}
    if(map){if(bias_local)mov(2,locals[bias]);else constant(2,bias);xmm_splat(2,2);}
    for(unsigned k=3;k<=6;k++)xmm_rr(0xef,k,k);
    cmp_imm(ic,bound-8);size_t to_reduce=near_cond(0x87);
    size_t vec=n;
    for(unsigned k=0;k<4;k++){
        size_t disp=arrays[a].offset+16*k;
        xmm_mem(0x6f,0,ic,disp);
        if(map){
            if(!bits)xmm_rr(0xef,0,0);
            else if(bits==1){if(shifts[0])xmm_shift(0,shifts[0]);}
            else{xmm_copy(1,0);if(shifts[0])xmm_shift(0,shifts[0]);xmm_shift(1,shifts[1]);xmm_rr(0xd4,0,1);}
            if(bias_local||bias)xmm_rr(subtract?0xfb:0xd4,0,2);
            xmm_mem(0x7f,0,ic,disp);
        }
        xmm_rr(0xd4,3+k,0);
    }
    add_imm(ic,8);cmp_imm(ic,bound-8);size_t again=near_cond(0x86);patch_near(again,vec);
    patch_near(to_reduce,n);
    xmm_rr(0xd4,3,4);xmm_rr(0xd4,5,6);xmm_rr(0xd4,3,5);
    xmm_copy(0,3);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(0xd4,3,0);
    gpr_from_xmm(0,3);rr(0x01,sum_reg,0);
    cmp_imm(ic,bound);jump(0x83,end);
    if(map){constant(1,mul);if(!bias_local)constant(2,bias);}
    size_t tail=n;
    arraymem(0x8b,0,ic,a);
    if(map){multiply_reg(0,1);if(bias_local||bias)rr(subtract?0x29:0x01,0,bias_local?locals[bias]:2);arraymem(0x89,0,ic,a);}
    rr(0x01,sum_reg,0);add_imm(ic,1);cmp_imm(ic,bound);
    size_t tail_again=near_cond(0x82);patch_near(tail_again,tail);
    return end-i;
}
/* Composition of a verified rectangular two-level loop.
 * One element step: x'=A*x+B*r+C, s'=s+D*x+E*r+F, r'=r+L.
 * Base D=A,E=B,F=C,L=1 because the updated element is summed.
 * Apply selected powers to symbolic coefficients x=alpha*x0+beta,
 * s=gamma*x0+delta, then materialize every final element exactly once.
 * All calculations are modulo 2^64; no division, traps or effects.
 * Private workspace is disjoint from source arrays and call frames. */
enum ComposeSlot { CA,CB,CC,CD,CE,CF,CL, NEXT=7, ALPHA=14,BETA,GAMMA,DELTA,COUNT,INIT_SUM,CSLOTS };
static size_t compose_slot(unsigned slot){return feature_offset()+8+slot*8;}
static void cs_load(unsigned r,unsigned slot){stackmem(0x8b,r,compose_slot(slot));}
static void cs_save(unsigned r,unsigned slot){stackmem(0x89,r,compose_slot(slot));}
static void cs_constant(unsigned slot,uint64_t value){constant(0,value);cs_save(0,slot);}
static void cs_product(unsigned left,unsigned right){
    cs_load(1,left);
    if(optimize&&compact_mem){rex(1,4);OP(0x0f,0xaf);stack_address(1,compose_slot(right));}
    else{cs_load(2,right);multiply_reg(1,2);}
    rr(0x01,0,1);
}
static void cs_scaled_reg(unsigned slot,unsigned reg){
    cs_load(1,slot);multiply_reg(1,reg);rr(0x01,0,1);
}
static void cs_add(unsigned slot){
    if(optimize&&compact_mem){rex(0,4);emit(0x03);stack_address(0,compose_slot(slot));}
    else{cs_load(1,slot);rr(0x01,0,1);}
}
static void cs_square(void){
    if(optimize&&compact_mem){
        /* CA, CD, CL recur across square equations. Cache each once
         * in scratch rsi/rdi/r11, all disjoint from live local registers.
         * NEXT bank remains separate; old values survive until copyback. */
        cs_load(6,CA);cs_load(7,CD);cs_load(11,CL);
        mov(0,6);multiply_reg(0,6);cs_save(0,NEXT+CA);
        cs_load(0,CB);cs_scaled_reg(CB,6);cs_save(0,NEXT+CB);
        cs_load(0,CC);cs_scaled_reg(CC,6);cs_scaled_reg(CB,11);cs_save(0,NEXT+CC);
        mov(0,7);multiply_reg(0,6);rr(0x01,0,7);cs_save(0,NEXT+CD);
        cs_load(0,CE);rr(0x01,0,0);cs_scaled_reg(CB,7);cs_save(0,NEXT+CE);
        cs_load(0,CF);rr(0x01,0,0);cs_scaled_reg(CC,7);cs_scaled_reg(CE,11);cs_save(0,NEXT+CF);
        mov(0,11);rr(0x01,0,0);cs_save(0,NEXT+CL);
        for(unsigned k=0;k<7;k++){cs_load(0,NEXT+k);cs_save(0,k);}
        return;
    }
    constant(0,0);cs_product(CA,CA);cs_save(0,NEXT+CA);
    cs_load(0,CB);cs_product(CA,CB);cs_save(0,NEXT+CB);
    cs_load(0,CC);cs_product(CA,CC);cs_product(CB,CL);cs_save(0,NEXT+CC);
    cs_load(0,CD);cs_product(CD,CA);cs_save(0,NEXT+CD);
    cs_load(0,CE);rr(0x01,0,0);cs_product(CD,CB);cs_save(0,NEXT+CE);
    cs_load(0,CF);rr(0x01,0,0);cs_product(CD,CC);cs_product(CE,CL);cs_save(0,NEXT+CF);
    cs_load(0,CL);rr(0x01,0,0);cs_save(0,NEXT+CL);
    for(unsigned k=0;k<7;k++){cs_load(0,NEXT+k);cs_save(0,k);}
}
static void cs_apply(unsigned round_reg){
    cs_load(0,GAMMA);cs_product(CD,ALPHA);cs_save(0,GAMMA);
    cs_load(0,DELTA);cs_product(CD,BETA);cs_scaled_reg(CE,round_reg);cs_add(CF);cs_save(0,DELTA);
    constant(0,0);cs_product(CA,ALPHA);cs_save(0,ALPHA);
    cs_load(0,CC);cs_product(CA,BETA);cs_scaled_reg(CB,round_reg);cs_save(0,BETA);
    cs_load(0,CL);rr(0x01,round_reg,0);
}
/* Arrays are private to main; functions cannot access them. Conservative
 * suffix proof: reject every later read of this array and every edge back
 * to the region or its predecessors, including unreachable code. */
/* Apply a selected power directly to the aggregate S and total T,
 * rather than retaining per-element alpha/beta/gamma/delta coefficients. */
static void cs_apply_aggregate(unsigned round_reg,unsigned sum_reg){
    constant(0,0);cs_product(CD,INIT_SUM);cs_scaled_reg(CE,round_reg);cs_add(CF);rr(0x01,sum_reg,0);
    constant(0,0);cs_product(CA,INIT_SUM);cs_scaled_reg(CB,round_reg);cs_add(CC);cs_save(0,INIT_SUM);
    cs_load(0,CL);rr(0x01,round_reg,0);
}
static int dead_array_suffix(size_t end,size_t a){
    for(size_t k=end;k<ni;k++){
        Ins x=ir[k];
        if(x.op==ALOAD&&x.arg==a)return 0;
        if((x.op==JMP||x.op==JZ)&&x.arg<end)return 0;
    }
    return 1;
}
typedef struct {size_t first;uint64_t idx,bound,a,scale,bias;int local,subtract;} InitPlan;
/* Exact read-only hash consumer: reset index, scan the entire initialized
 * and updated prefix, total=(total^a[i])*K, increment index. A later
 * read or re-entry makes the array observable and rejects this path. */
static size_t match_hash_suffix(size_t start,uint64_t idx,uint64_t bound,uint64_t a,uint64_t total,uint64_t *factor){
    size_t p=start;uint64_t end64;
    if(!match_ir(&p,ni,ICON,0)||!match_ir(&p,ni,STORE,idx))return 0;
    size_t loop=p;
    if(!match_ir(&p,ni,LOAD,idx)||!match_ir(&p,ni,ICON,bound)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni)return 0;
    if(!match_ir(&p,end,LOAD,total)||!match_ir(&p,end,LOAD,idx)||
       !match_ir(&p,end,ALOAD,a)||!match_ir(&p,end,XOR,U64)||
       !read_ir(&p,end,ICON,factor)||!match_ir(&p,end,MUL,U64)||
       !match_ir(&p,end,STORE,total)||!match_ir(&p,end,LOAD,idx)||
       !match_ir(&p,end,ICON,1)||!match_ir(&p,end,ADD,U64)||
       !match_ir(&p,end,STORE,idx)||!match_ir(&p,end,JMP,loop)||p!=end)return 0;
    return dead_array_suffix(end,a)?end:0;
}
static size_t compose_loop(size_t start,const InitPlan *init){
    size_t p=start;uint64_t round,limit,end64,idx,bound,inner_end64,a,total,mul=1,bias=0;
    if(!read_ir(&p,ni,LOAD,&round)||!read_ir(&p,ni,LOAD,&limit)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end>=ni||end<=p||round==limit||
       !match_ir(&p,end,ICON,0)||!read_ir(&p,end,STORE,&idx))return 0;
    size_t inner=p;
    if(!match_ir(&p,end,LOAD,idx)||!read_ir(&p,end,ICON,&bound)||
       !match_ir(&p,end,LT,0)||!read_ir(&p,end,JZ,&inner_end64))return 0;
    size_t inner_end=(size_t)inner_end64;
    if(inner_end<=p||inner_end>=end||!bound||bound>ELEMENTMAX||
       !match_ir(&p,inner_end,LOAD,idx)||!match_ir(&p,inner_end,LOAD,idx)||
       !read_ir(&p,inner_end,ALOAD,&a))return 0;
    if(p+1<inner_end&&ir[p].op==ICON&&ir[p+1].op==MUL){
        mul=ir[p++].arg;if(!match_ir(&p,inner_end,MUL,U64))return 0;
    }
    int bias_local=0,subtract=0;
    if(p+1<inner_end&&(ir[p].op==LOAD||ir[p].op==ICON)&&(ir[p+1].op==ADD||ir[p+1].op==SUB)){
        bias_local=ir[p].op==LOAD;bias=ir[p++].arg;subtract=ir[p].op==SUB;
        if(ir[p++].arg!=U64)return 0;
    }
    if(!match_ir(&p,inner_end,ASTORE,a)||!read_ir(&p,inner_end,LOAD,&total)||
       !match_ir(&p,inner_end,LOAD,idx)||!match_ir(&p,inner_end,ALOAD,a)||
       !match_ir(&p,inner_end,ADD,U64)||!match_ir(&p,inner_end,STORE,total)||
       !match_ir(&p,inner_end,LOAD,idx)||!match_ir(&p,inner_end,ICON,1)||
       !match_ir(&p,inner_end,ADD,U64)||!match_ir(&p,inner_end,STORE,idx)||
       !match_ir(&p,inner_end,JMP,inner)||p!=inner_end||
       !match_ir(&p,end,LOAD,round)||!match_ir(&p,end,ICON,1)||
       !match_ir(&p,end,ADD,U64)||!match_ir(&p,end,STORE,round)||
       !match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(a>=narr||bound>arrays[a].length||idx==round||idx==limit||
       idx==total||total==round||total==limit||
       (bias_local&&(bias==idx||bias==total)))return 0;
    /* Exact inner/outer shapes already validate internal edges.
     * No external branch may enter the collapsed region's interior. */
    for(size_t k=0;k<ni;k++){
        if(k>=start&&k<end)continue;
        if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>start&&ir[k].arg<end)return 0;
    }
    size_t stream_end=0;uint64_t hash_factor=0;
    if(init){
        if(init->a!=a||init->idx!=idx||init->bound<bound)return 0;
        if(!dead_array_suffix(end,a)){
            /* Initial bias must survive until the hash consumer. Exclude
             * round and total, which the recurrence changes. */
            if(!stream_live||narr!=1||init->bound!=bound||
               (init->local&&(init->bias==round||init->bias==total||init->bias==idx)))return 0;
            stream_end=match_hash_suffix(end,idx,bound,a,total,&hash_factor);
            if(!stream_end)return 0;
        }
        /* No edge from outside either loop may enter the fused region.
         * The initial loop is the first statement after declarations. */
        for(size_t k=0;k<ni;k++){
            size_t region_end=stream_end?stream_end:end;
            if(k>=init->first&&k<region_end)continue;
            if((ir[k].op==JZ||ir[k].op==JMP)&&ir[k].arg>=init->first&&ir[k].arg<region_end)return 0;
        }
        if(plan_only){planned_array=a;planned_end=stream_end?stream_end:end;return planned_end-start;}
        uint64_t tri=bound*(bound-1)/2;
        if(init->local){
            mov(0,locals[init->bias]);constant(1,bound);multiply_reg(0,1);
            if(init->subtract){OP(0x48,0xf7,0xd8);}
            constant(1,tri*init->scale);rr(0x01,0,1);
        }else{
            uint64_t b=init->subtract?UINT64_C(0)-init->bias:init->bias;
            constant(0,tri*init->scale+bound*b);
        }
        cs_save(0,INIT_SUM);
        /* The initial loop completed even when the outer loop is zero-trip. */
        constant(locals[idx],init->bound);
    }
    unsigned r=locals[round],lim=locals[limit],ic=locals[idx],sum=locals[total];
    size_t zero_stream=0;
    if(stream_end){cs_constant(ALPHA,1);cs_constant(BETA,0);cs_constant(GAMMA,0);cs_constant(DELTA,0);}
    rr(0x39,r,lim);
    if(stream_end)zero_stream=near_cond(0x83);else jump(0x83,end); /* zero rounds */
    mov(0,lim);rr(0x29,0,r);cs_save(0,COUNT);
    uint64_t coeff=bias_local&&bias==round?(subtract?UINT64_MAX:1):0;
    int aggregate=virtual_main&&init&&!stream_end;
    if(aggregate)coeff*=bound;
    cs_constant(CA,mul);cs_constant(CD,mul);cs_constant(CB,coeff);cs_constant(CE,coeff);
    if(bias_local&&bias!=round){
        mov(0,locals[bias]);if(subtract) {OP(0x48,0xf7,0xd8);}
        if(aggregate){constant(1,bound);multiply_reg(0,1);}
        cs_save(0,CC);cs_save(0,CF);
    }else{
        uint64_t c=bias_local?0:subtract?UINT64_C(0)-bias:bias;
        if(aggregate)c*=bound;
        cs_constant(CC,c);cs_constant(CF,c);
    }
    cs_constant(CL,1);
    if(!aggregate&&!stream_end){cs_constant(ALPHA,1);cs_constant(BETA,0);cs_constant(GAMMA,0);cs_constant(DELTA,0);}
    size_t bit_loop=n;
    cs_load(0,COUNT);OP(0x48,0xa9);imm(1,4);size_t skip=near_cond(0x84);
    if(aggregate)cs_apply_aggregate(r,sum);else cs_apply(r);patch_near(skip,n);
    cs_load(0,COUNT);OP(0x48,0xd1,0xe8);cs_save(0,COUNT);
    size_t done=near_cond(0x84);cs_square();
    OP(0xe9);size_t again=n;imm(0,4);patch_near(again,bit_loop);
    patch_near(done,n);
    /* One materialization pass. Preserve all elements outside the prefix.
     * gamma/delta accumulate every intermediate updated value in the ring. */
    if(stream_end){
        patch_near(zero_stream,n);
        /* Total of all intermediate updates, including zero-trip identity. */
        cs_load(0,INIT_SUM);cs_load(2,GAMMA);multiply_reg(0,2);rr(0x01,sum,0);
        cs_load(2,DELTA);constant(0,bound);multiply_reg(0,2);rr(0x01,sum,0);
        /* Final a[i] = alpha*(scale*i+bias)+beta. Generate it by
         * induction, one addition per element, without array memory. */
        if(init->local)mov(0,locals[init->bias]);else constant(0,init->bias);
        if(init->subtract)OP(0x48,0xf7,0xd8);
        cs_load(6,ALPHA);multiply_reg(0,6);cs_load(1,BETA);rr(0x01,0,1);mov(6,0);
        cs_load(2,ALPHA);constant(1,init->scale);multiply_reg(2,1);
        constant(7,hash_factor);constant(ic,0);
        size_t scan=n;
        rr(0x31,sum,6);multiply_reg(sum,7);rr(0x01,6,2);
        add_imm(ic,1);cmp_imm(ic,bound);size_t next=near_cond(0x82);patch_near(next,scan);
        return stream_end-start;
    }
    if(aggregate){constant(ic,bound);}
    else if(init){
        cs_load(0,INIT_SUM);cs_load(2,GAMMA);multiply_reg(0,2);rr(0x01,sum,0);
        cs_load(2,DELTA);constant(0,bound);multiply_reg(0,2);rr(0x01,sum,0);
        constant(ic,bound);
    }else if(!reduce_compose){
    constant(ic,0);cs_load(6,ALPHA);cs_load(7,BETA);cs_load(2,GAMMA);cs_load(11,DELTA);
    size_t scan=n;
    arraymem(0x8b,0,ic,a);mov(1,0);multiply_reg(1,2);rr(0x01,1,11);rr(0x01,sum,1);
    multiply_reg(0,6);rr(0x01,0,7);arraymem(0x89,0,ic,a);
    add_imm(ic,1);cmp_imm(ic,bound);size_t next=near_cond(0x82);patch_near(next,scan);
    }else{
        /* Sum(gamma*x+delta) = gamma*Sum(x)+bound*delta in Z/2^64.
         * A live array still receives exactly the original final values.
         * A dead array need not be written; when gamma=0 no reads are needed. */
        int dead=dead_array_suffix(end,a);
        constant(ic,0);constant(1,0);
        cs_load(2,GAMMA);cs_load(11,DELTA);
        size_t skip_scan=0;
        if(dead){rr(0x85,2,2);skip_scan=near_cond(0x84);}
        else{cs_load(6,ALPHA);cs_load(7,BETA);}
        size_t scan=n;
        arraymem(0x8b,0,ic,a);rr(0x01,1,0);
        if(!dead){multiply_reg(0,6);rr(0x01,0,7);arraymem(0x89,0,ic,a);}
        add_imm(ic,1);cmp_imm(ic,bound);size_t next=near_cond(0x82);patch_near(next,scan);
        if(dead){patch_near(skip_scan,n);constant(ic,bound);}
        multiply_reg(1,2);rr(0x01,sum,1);
        constant(0,bound);multiply_reg(0,11);rr(0x01,sum,0);
    }
    return end-start;
}
/* Match only the first body loop, with a literal zero index declaration.
 * No arrays escape main, and the composed region must prove dead suffix.
 * Arithmetic is total u64; the exact bounds prove every omitted store safe.
 * Unsupported shapes emit exactly the V17 path. */
static size_t fold_initial_loop(size_t start){
    if(start!=prefix||!fold_init||!reduce_compose||!compose_arrays)return 0;
    size_t p=start;uint64_t end64;
    InitPlan z={0};z.first=start;z.scale=1;
    if(!read_ir(&p,ni,LOAD,&z.idx)||!read_ir(&p,ni,ICON,&z.bound)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||!z.bound||z.bound>ELEMENTMAX)return 0;
    int zero=0;
    for(size_t k=0;k<start;k++)if(ir[k].op==STORE&&ir[k].arg==z.idx)
        zero=k>0&&ir[k-1].op==ICON&&ir[k-1].arg==0;
    if(!zero||!match_ir(&p,end,LOAD,z.idx)||!match_ir(&p,end,LOAD,z.idx))return 0;
    if(p+1<end&&ir[p].op==ICON&&ir[p+1].op==MUL){
        z.scale=ir[p++].arg;if(!match_ir(&p,end,MUL,U64))return 0;
    }
    if(p+1<end&&(ir[p].op==ICON||ir[p].op==LOAD)&&(ir[p+1].op==ADD||ir[p+1].op==SUB)){
        z.local=ir[p].op==LOAD;z.bias=ir[p++].arg;z.subtract=ir[p].op==SUB;
        if(ir[p++].arg!=U64||(z.local&&z.bias==z.idx))return 0;
    }
    if(!read_ir(&p,end,ASTORE,&z.a)||z.a>=narr||z.bound>arrays[z.a].length||
       !match_ir(&p,end,LOAD,z.idx)||!match_ir(&p,end,ICON,1)||
       !match_ir(&p,end,ADD,U64)||!match_ir(&p,end,STORE,z.idx)||
       !match_ir(&p,end,JMP,start)||p!=end)return 0;
    size_t composed=compose_loop(end,&z);
    return composed?end-start+composed:0;
}
/* Backward may-liveness over the verified instruction CFG. A dead
 * STORE can be omitted only with its entire total, effect-free RHS.
 * Declarations stay intact for initialization and other pass contracts.
 * This is emission-only: no IR rewriting, no changed branch topology. */
static void plan_dead_stores(void){
    memset(legacy.dead_span,0,legacy.count*sizeof(*legacy.dead_span));
    if(!optimize||!dead_stores)return;
    memset(legacy.live_in,0,legacy.count*sizeof(*legacy.live_in));memset(legacy.live_out,0,legacy.count*sizeof(*legacy.live_out));
    int changed=1;
    for(unsigned pass=0;changed&&pass<128;pass++){
        changed=0;
        for(size_t k=ni;k-->0;){
            Ins x=ir[k];unsigned out=0;
            if(x.op==JMP||x.op==JZ)out|=legacy.live_in[x.arg];
            if(x.op!=JMP&&x.op!=RET&&x.op!=EXIT&&x.op!=END_BODY&&k+1<ni)out|=legacy.live_in[k+1];
            unsigned in=out;
            if(x.op==STORE)in&=~(1u<<x.arg);
            if(x.op==LOAD)in|=1u<<x.arg;
            if(in!=legacy.live_in[k]||out!=legacy.live_out[k])changed=1;
            legacy.live_in[k]=in;legacy.live_out[k]=out;
        }
    }
    if(changed)return; /* fail closed if the bounded analysis did not settle */
    size_t start=prefix;
    int pure_rhs=1;
    for(size_t k=prefix;k<ni;k++){
        Ins x=ir[k];
        if(x.op==STORE){
            if(pure_rhs&&start<k&&!(legacy.live_out[k]&(1u<<x.arg)))legacy.dead_span[start]=k-start+1;
            start=k+1;pure_rhs=1;
        }else if(x.op==JZ||x.op==JMP||x.op==RET||x.op==EXIT||x.op==WRITE||x.op==ASTORE||x.op==END_BODY){
            start=k+1;pure_rhs=1;
        }else if(x.op!=ICON&&x.op!=BCON&&x.op!=LOAD&&x.op!=CAST&&!total_op(x.op))pure_rhs=0;
    }
    /* Verified branches land only at empty stack boundaries. Explicitly
     * reject any skipped span containing an incoming interior edge. */
    for(size_t k=0;k<ni;k++)if(ir[k].op==JZ||ir[k].op==JMP){
        size_t t=ir[k].arg;
        for(size_t j=t;j>prefix;){--j;if(legacy.dead_span[j]&&j+legacy.dead_span[j]>t)legacy.dead_span[j]=0;}
    }
}
/* Research-only measurement ABI: append elapsed nanoseconds to the
 * ordinary 8-byte output. CLOCK_MONOTONIC_RAW via Linux x86-64 syscall.
 * Instrument only a single-output body with an exact final LOAD/WRITE/
 * ICON/EXIT tail. Locals survive syscall; expression stack is empty. */
/* Research-only invariant TSC timing. CPUID runs before source locals
 * are initialized. Require RDTSCP and invariant TSC; reject migration
 * by comparing TSC_AUX. Units are reference-clock ticks, not core cycles. */
static void tsc_require(void){
    constant(0,UINT64_C(0x80000000));OP(0x0f,0xa2);
    OP(0x3d);imm(UINT64_C(0x80000007),4);size_t missing=near_cond(0x82);
    constant(0,UINT64_C(0x80000001));OP(0x0f,0xa2);
    OP(0xf7,0xc2);imm(UINT64_C(1)<<27,4);size_t no_rdtscp=near_cond(0x84);
    constant(0,UINT64_C(0x80000007));OP(0x0f,0xa2);
    OP(0xf7,0xc2);imm(UINT64_C(1)<<8,4);size_t ready=near_cond(0x85);
    patch_near(missing,n);patch_near(no_rdtscp,n);
    constant(0,60);constant(7,77);OP(0x0f,0x05);
    patch_near(ready,n);
}
static void tsc_stamp(int finish){
    /* MFENCE orders earlier stores, RDTSCP orders earlier execution and
     * loads, LFENCE prevents subsequent execution crossing the sample. */
    OP(0x0f,0xae,0xf0,0x0f,0x01,0xf9,0x0f,0xae,0xe8);
    OP(0x48,0xc1,0xe2,0x20);rr(0x09,0,2);
    if(finish){
        stackmem(0x8b,2,timer_base+8);rr(0x39,1,2);
        size_t same=near_cond(0x84);
        constant(0,60);constant(7,77);OP(0x0f,0x05);
        patch_near(same,n);
        stackmem(0x8b,2,timer_base+16);rr(0x29,0,2);
    }else stackmem(0x89,1,timer_base+8);
    stackmem(0x89,0,timer_base+16);
}
static void timer_stamp(int finish){
    if(bench_tsc){tsc_stamp(finish);return;}
    constant(0,228);constant(7,4);OP(0x48,0x8d,0xb4,0x24);imm(timer_base,4);OP(0x0f,0x05);
    OP(0x48,0x85,0xc0,0x74,12);constant(0,60);constant(7,77);OP(0x0f,0x05);
    stackmem(0x8b,0,timer_base);constant(1,1000000000);multiply_reg(0,1);
    stackmem(0x8b,1,timer_base+8);rr(0x01,0,1);
    if(finish){stackmem(0x8b,1,timer_base+16);rr(0x29,0,1);}
    stackmem(0x89,0,timer_base+16);
}
static void plan_timer(void){
    if(!bench_kernel)return;
    if(ni<4||ni-4<prefix||ir[ni-4].op!=LOAD||ir[ni-3].op!=WRITE||ir[ni-2].op!=ICON||ir[ni-1].op!=EXIT)
        fail("bench-kernel requires final local write and literal exit");
    timer_end=ni-4;
    for(size_t k=0;k<ni;k++){
        Ins x=ir[k];
        if((x.op==WRITE&&k!=ni-3)||(x.op==READ&&k>=prefix)||
           ((x.op==JMP||x.op==JZ)&&x.arg>timer_end))fail("unsupported bench-kernel control or I/O");
    }
}
/* Immutable-local facts plus maximal constant subtrees of verified
 * postfix expressions. No changes to the original IR or CFG: the earlier
 * loop matchers and proof passes still see their original instruction shape.
 * Facts are established only by declarations; a syntactic body write
 * invalidates a local for the entire function/main. Parameters unknown.
 * Effectful or trapping nodes cannot become known; nonzero constant MOD
 * is total and may fold. All arithmetic is unsigned and width-normalized. */
typedef struct {uint64_t v;size_t first;int known;} ConstValue;
static uint64_t fold_mask(enum Type t){
    return t==U8?UINT64_C(255):t==U16?UINT64_C(65535):t==U32?UINT32_MAX:UINT64_MAX;
}
/* Bounded concrete evaluator of already verified function IR.
 * Only calls with fully known, total argument expressions are candidates.
 * The language forbids I/O and arrays in functions. A trap, unsupported
 * operation, or budget exhaustion returns failure; native code is retained.
 * No host recursion beyond the verified earlier-definition call DAG. */
enum { CALL_EVAL_LIMIT=4096, CALL_EVAL_GLOBAL=200000 };
static unsigned call_eval_global=CALL_EVAL_GLOBAL;
static int eval_const_call(size_t f,const uint64_t *args,uint64_t *result,unsigned *budget,unsigned depth){
    if(f>=nfunc||depth>=FMAX)return 0;
    const Function *fn=&funcs[f];
    uint64_t vars[VMAX]={0},st[SMAX];size_t d=0,pc=0;
    for(size_t j=0;j<fn->argc;j++)vars[j]=args[j];
    while(pc<fn->count){
        if(!*budget||!call_eval_global)return 0;
        --*budget;--call_eval_global;
        Ins x=fn->body[pc++];uint64_t a,b,v=0;
        switch(x.op){
        case ICON:case BCON:st[d++]=x.arg;break;
        case LOAD:st[d++]=vars[x.arg];break;
        case STORE:vars[x.arg]=st[--d];break;
        case CAST:st[d-1]&=fold_mask((enum Type)x.arg);break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            b=st[--d];a=st[d-1];
            switch(x.op){
            case ADD:v=a+b;break;
            case SUB:v=a-b;break;
            case MUL:v=a*b;break;
            case XOR:v=a^b;break;
            case MOD:if(!b)return 0;v=a%b;break;
            case LT:v=a<b;break;
            case EQ:v=a==b;break;
            case NE:v=a!=b;break;
            default:return 0;
            }
            if(x.op<LT)v&=fold_mask((enum Type)x.arg);
            st[d-1]=v;break;
        case JZ:if(!st[--d])pc=x.arg;break;
        case JMP:pc=x.arg;break;
        case CALL:{
            size_t argc=funcs[x.arg].argc;
            d-=argc;
            if(!eval_const_call(x.arg,st+d,&v,budget,depth+1))return 0;
            st[d++]=v;break;
        }
        case RET:*result=st[--d];return 1;
        default:return 0;
        }
    }
    return 0;
}
static void note_const(ConstValue v,size_t end){
    if(v.known&&v.first<end){legacy.const_span[v.first]=end-v.first+1;legacy.const_value[v.first]=v.v;}
}
static void plan_constants(void){
    memset(legacy.const_span,0,legacy.count*sizeof(*legacy.const_span));
    if(!optimize||!const_fold)return;
    unsigned mutable=0;ConstValue fact[VMAX]={{0}},st[SMAX];size_t d=0;
    for(size_t j=prefix;j<ni;j++)if(ir[j].op==STORE)mutable|=1u<<ir[j].arg;
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];ConstValue a,b,v={0,j,0};
        switch(x.op){
        case ICON:case BCON:v.v=x.arg;v.known=1;st[d++]=v;break;
        case LOAD:v.v=fact[x.arg].v;v.known=fact[x.arg].known;st[d++]=v;break;
        case READ:st[d++]=v;break;
        case SHL64:case SHR64:
            a=st[d-1];if(a.known)a.v=x.op==SHL64?a.v<<x.arg:a.v>>x.arg;
            st[d-1]=a;note_const(a,j);break;
        case CAST:
            a=st[d-1];a.v&=fold_mask((enum Type)x.arg);st[d-1]=a;note_const(a,j);break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            b=st[--d];a=st[d-1];v.first=a.first;
            v.known=a.known&&b.known&&(x.op!=MOD||b.v!=0);
            if(v.known){
                switch(x.op){
                case ADD:v.v=a.v+b.v;break;
                case SUB:v.v=a.v-b.v;break;
                case MUL:v.v=a.v*b.v;break;
                case XOR:v.v=a.v^b.v;break;
                case MOD:v.v=a.v%b.v;break;
                case LT:v.v=a.v<b.v;break;
                case EQ:v.v=a.v==b.v;break;
                case NE:v.v=a.v!=b.v;break;
                default:break;
                }
                if(x.op<LT)v.v&=fold_mask((enum Type)x.arg);
            }
            st[d-1]=v;note_const(v,j);break;
        case ALOAD:st[d-1].known=0;break;
        case CALL:{
            size_t argc=funcs[x.arg].argc;
            if(argc)v.first=st[d-argc].first;
            int known=1;uint64_t args[AMAX]={0};
            for(size_t aidx=0;aidx<argc;aidx++){
                ConstValue av=st[d-argc+aidx];known&=av.known;args[aidx]=av.v;
            }
            unsigned budget=CALL_EVAL_LIMIT;
            if(const_calls&&known&&eval_const_call(x.arg,args,&v.v,&budget,0)){
                v.known=1;
                /* Also handle zero-argument CALL: its span is one instruction. */
                legacy.const_span[v.first]=j-v.first+1;legacy.const_value[v.first]=v.v;
            }
            d-=argc;st[d++]=v;break;
        }
        case STORE:
            a=st[--d];
            if(j<prefix&&!(mutable&(1u<<x.arg)))fact[x.arg]=a;
            break;
        case ASTORE:d-=2;break;
        case WRITE:case EXIT:case RET:case JZ:--d;break;
        case JMP:case END_BODY:break;
        }
    }
}
/* Register-aware selection for pure u64 binary operations. The local
 * bank is disjoint from the expression stack. Preserve RHS when the
 * destination aliases it, particularly for noncommutative subtraction.
 * Deep expressions retain the established rax save/spill contract. */
static int direct_binary(Ins x){
    return x.arg==U64&&(x.op==ADD||x.op==SUB||x.op==MUL||x.op==XOR);
}
static void direct_assignment(unsigned dst,unsigned lhs,unsigned rhs,Ins op){
    if(dst==lhs){pure_reg(op,dst,rhs);return;}
    if(dst==rhs){
        if(op.op!=SUB){pure_reg(op,dst,lhs);return;}
        mov(11,lhs);pure_reg(op,11,rhs);mov(dst,11);return;
    }
    mov(dst,lhs);pure_reg(op,dst,rhs);
}
static void direct_rhs(size_t base,unsigned rhs,Ins op){
    if(base<5){pure_reg(op,scratch[base],rhs);return;}
    stackmem(0x89,0,472);unsigned lhs=get(base,0);
    pure_reg(op,lhs,rhs);put(base,lhs);stackmem(0x8b,0,472);
}
/* Exact wrapping u64 instruction selection; all source effects already
 * evaluated on the stack. RSP is never an expression register. LEA uses
 * a zero disp8 for rbp/r13 bases and excludes rsp/r12 as SIB index
 * (r12 is actually valid with REX.X, but conservatively fall back).
 * Flags are not live across any postfix arithmetic operation. */
static int short_imm(uint64_t v){return v<=INT32_MAX||v>=UINT64_MAX-UINT64_C(2147483647);}
static void small_imm(unsigned reg,unsigned ext,uint64_t v){
    rex(0,reg);
    int small=v<=127||v>=UINT64_MAX-126;
    emit(small?0x83:0x81);emit(0xc0|(ext<<3)|(reg&7));imm(v,small?1:4);
}
static void scale_lea(unsigned reg,unsigned scale){
    emit(0x48|((reg>>3)*7));emit(0x8d);
    unsigned base=reg&7;emit((base==5?0x40:0)|((reg&7)<<3)|4);
    emit((scale<<6)|((reg&7)<<3)|base);
    if(base==5)emit(0);
}
/* Bounded synthesis in Z/(2^64). Every candidate is a composition of
 * exact unary multiplication maps: shift, LEA, or NEG. The symbolic
 * product must equal the original constant modulo 2^64. This is a
 * proof for every input, not a sample-based equivalence assumption.
 * Cost is a static heuristic (8*estimated latency + encoded bytes);
 * actual CPU latency/throughput are measured separately. */
static unsigned super_atom_bytes(unsigned reg,uint64_t factor){
    if(factor==UINT64_MAX)return 3;
    if(factor==3||factor==5||factor==9)
        return (reg&7)==4?0:(reg&7)==5?5:4;
    if(factor>1&&!(factor&(factor-1)))return 4;
    return 0;
}
/* Retain the V32 unary search, including its exact ablation semantics.
 * The separate two-register search uses r11 only when the expression
 * stack is entirely in registers. Its first LEA preserves original x.
 * The second LEA computes a*x + 2^k*x or x + 2^k*a*x.
 * Every coefficient is proved in Z/(2^64), not guessed from samples.
 * Avoid replacing an existing V32 candidate even with --no-super.
 * Static latency heuristic: two simple LEAs vs one IMUL; CPU evidence
 * is separate. No memory, flags, or source-local side effects. */
static int super_old_candidate(uint64_t v){
    static const uint64_t factors[]={UINT64_MAX,2,3,4,5,8,9,16,32,64,128,256,512,1024,2048,4096,
        8192,16384,32768,65536,UINT64_C(1)<<32,UINT64_C(1)<<48,UINT64_C(1)<<63};
    if(v<=1||v==UINT64_MAX||!(v&(v-1))||v==3||v==5||v==9)return 1;
    for(size_t j=0;j<sizeof(factors)/sizeof(*factors);j++)
        for(size_t l=0;l<sizeof(factors)/sizeof(*factors);l++)
            if(factors[j]*factors[l]==v)return 1;
    return 0;
}
static void super_lea2(unsigned dst,unsigned base,unsigned index,unsigned scale){
    /* Only scratch bank 0,1,2,6,7 and r11 are accepted by caller. */
    emit(0x48|((dst>>3)<<2)|((index>>3)<<1)|(base>>3));emit(0x8d);
    unsigned mode=(base&7)==5?0x40:0;
    emit(mode|((dst&7)<<3)|4);emit((scale<<6)|((index&7)<<3)|(base&7));
    if(mode)emit(0);
}
static int super_two_register(unsigned reg,uint64_t v){
    if(!super_lea||v<2||v>81||super_old_candidate(v))return 0;
    if(reg!=0&&reg!=1&&reg!=2&&reg!=6&&reg!=7)return 0;
    for(unsigned a=0;a<4;a++){
        uint64_t f=1+(UINT64_C(1)<<a);
        for(unsigned b=0;b<4;b++){
            uint64_t scale=UINT64_C(1)<<b;
            if(f+scale==v){
                super_lea2(11,reg,reg,a);
                super_lea2(reg,11,reg,b);
                return 1;
            }
            if(1+f*scale==v){
                super_lea2(11,reg,reg,a);
                super_lea2(reg,reg,11,b);
                return 1;
            }
        }
    }
    return 0;
}
/* Alternative register-only lowering for exact 2^k +/- 1 coefficients.
 * MOV/SHL/ADD or SUB vs IMUL vs legacy LEA synthesis. r11 is dead only
 * with a fully register-resident expression stack. Never touch flags or
 * scratch across a source branch; verified IR consumes the result.
 * Policy is explicit, not inferred from a vendor name or build host. */
/* Opt-in bounded exact coefficient search. Two independent LEAs form
 * a*x and b*x, then a third combines them at scale 1/2/4/8.
 * Two dependency levels, three uops in the model (not CPU proof).
 * Existing unary/two-register policies take precedence. No additional
 * scratch register; r11 is dead at the verified register-stack sites.
 * All arithmetic is modulo 2^64. Never modify existing default lowering. */
static int super_parallel_multiply(unsigned reg,uint64_t v){
    if(!super_parallel||!super_opt||!super_lea||mul_policy||
       v<2||v>81||super_old_candidate(v))return 0;
    if(reg!=0&&reg!=1&&reg!=2&&reg!=6&&reg!=7)return 0;
    for(unsigned a=0;a<4;a++)for(unsigned b=0;b<4;b++)for(unsigned k=0;k<4;k++){
        uint64_t x=1+(UINT64_C(1)<<a),y=1+(UINT64_C(1)<<b),s=UINT64_C(1)<<k;
        int flip=0;
        if(x+y*s!=v){if(y+x*s!=v)continue;flip=1;}
        super_lea2(11,reg,reg,a);
        super_lea2(reg,reg,reg,b);
        if(flip)super_lea2(reg,reg,11,k);
        else super_lea2(reg,11,reg,k);
        return 1;
    }
    return 0;
}
static int policy_multiply(unsigned reg,uint64_t v){
    if(!mul_policy||!super_opt||!super_lea||
       (reg!=0&&reg!=1&&reg!=2&&reg!=6&&reg!=7))return 0;
    unsigned shift=0;int subtract=0;
    for(unsigned k=3;k<=10;k++){
        uint64_t p=UINT64_C(1)<<k;
        if(v==p-1||v==p+1){shift=k;subtract=v==p-1;break;}
    }
    if(!shift)return 0;
    if(mul_policy==2){
        rex(reg,reg);int small=v<=127;
        emit(small?0x6b:0x69);emit(0xc0|((reg&7)<<3)|(reg&7));imm(v,small?1:4);
    }else{
        mov(11,reg);rex(0,reg);emit(0xc1);emit(0xe0|(reg&7));emit(shift);
        rr(subtract?0x29:0x01,reg,11);
    }
    return 1;
}
static int strength_mul(unsigned reg,uint64_t v);
static int super_multiply(unsigned reg,uint64_t v){
    if(!super_opt||!short_imm(v))return 0;
    static const uint64_t factors[]={
        UINT64_MAX,2,3,4,5,8,9,16,32,64,128,256,512,1024,2048,4096,
        8192,16384,32768,65536,UINT64_C(1)<<32,UINT64_C(1)<<48,UINT64_C(1)<<63
    };
    enum { FACTORS=sizeof(factors)/sizeof(factors[0]) };
    unsigned best=24+(v<=127||v>=UINT64_MAX-126?4:7);
    uint64_t a=0,b=0;
    for(size_t j=0;j<FACTORS;j++){
        unsigned x=super_atom_bytes(reg,factors[j]);if(!x)continue;
        for(size_t l=0;l<FACTORS;l++){
            unsigned y=super_atom_bytes(reg,factors[l]);if(!y)continue;
            if(factors[j]*factors[l]!=v)continue;
            unsigned cost=16+x+y;
            if(cost<best){best=cost;a=factors[j];b=factors[l];}
        }
    }
    if(!a)return 0;
    /* Atoms are recognized by strength_mul before its synthesis fallback,
     * so these two calls cannot recurse into the search. */
    if(!strength_mul(reg,a)||!strength_mul(reg,b))fail("internal super atom");
    return 1;
}
static int strength_mul(unsigned reg,uint64_t v){
    if(!v){constant(reg,0);return 1;}
    if(v==1)return 1;
    if(v==UINT64_MAX){rex(0,reg);emit(0xf7);emit(0xd8|(reg&7));return 1;}
    if(!(v&(v-1))){
        unsigned shift=0;while((v>>shift)!=1)shift++;
        rex(0,reg);emit(0xc1);emit(0xe0|(reg&7));imm(shift,1);return 1;
    }
    if((v==3||v==5||v==9)&&(reg&7)!=4){scale_lea(reg,v==3?1:v==5?2:3);return 1;}
    return super_multiply(reg,v);
}
/* V98 bounded coefficient equivalence class. Every node represents
 * multiplication by an exact residue in Z/(2^64). Extract among
 * direct IMUL, signed two-power sums, and two-LEA expressions.
 * Model score = 8*dependency latency + encoded bytes. It is not
 * measured CPU latency; register moves conservatively cost one.
 * A fixed-size direct-mapped cache bounds repeated searches.
 * Only call at sites where R11 is dead and dst is not R11/RSP/R12. */
enum { V98_CACHE=256 };
typedef struct {unsigned kind,a,b,sub,score,bytes;} V98Plan;
typedef struct {uint64_t value;unsigned reg,valid;V98Plan plan;} V98Cache;
static V98Cache v98_cache[V98_CACHE];
static unsigned v98_searches,v98_hits,v98_emitted,v98_old_bytes,v98_new_bytes;
static void v98_shift(unsigned reg,unsigned k){
    if(k){rex(0,reg);emit(0xc1);emit(0xe0|(reg&7));emit(k);}
}
static void v98_emit_plan(unsigned reg,V98Plan p){
    if(p.kind==1){
        mov(11,reg);v98_shift(reg,p.a);v98_shift(11,p.b);
        rr(p.sub?0x29:0x01,reg,11);
    }else if(p.kind==2){
        super_lea2(11,reg,reg,p.a);
        super_lea2(reg,11,reg,p.b);
    }else if(p.kind==3){
        super_lea2(11,reg,reg,p.a);
        super_lea2(reg,reg,11,p.b);
    }
}
static uint64_t v98_residue(V98Plan p){
    uint64_t a=UINT64_C(1)<<p.a,b=UINT64_C(1)<<p.b;
    if(p.kind==1)return p.sub?a-b:a+b;
    if(p.kind==2)return 1+a+b;
    if(p.kind==3)return 1+(1+a)*b;
    return 0;
}
static void v98_consider(unsigned reg,uint64_t v,V98Plan p,V98Plan *best){
    if(v98_residue(p)!=v)return;
    unsigned latency=p.kind==1?2u+(p.a||p.b):2u;
    /* R11 copy and independent shifts are modeled conservatively.
     * A two-power form is at most 14 encoded bytes; LEA <=5 each. */
    p.bytes=p.kind==1?6u+4u*(!!p.a+!!p.b):8u+((reg&7)==5);
    p.score=8u*latency+p.bytes;
    if(p.score<best->score&&p.bytes<=best->bytes+4u)*best=p;
}
static V98Plan v98_select(unsigned reg,uint64_t v){
    unsigned slot=(unsigned)((v^(v>>32)^reg*UINT64_C(0x9e3779b9))&(V98_CACHE-1));
    V98Cache *entry=&v98_cache[slot];
    if(entry->valid&&entry->value==v&&entry->reg==reg){v98_hits++;return entry->plan;}
    v98_searches++;
    /* Preserve existing unary and two-factor fast forms. Estimate
     * a generic wide constant as MOVABS + register IMUL. */
    unsigned bytes=short_imm(v)?(v<=127||v>=UINT64_MAX-126?4u:7u):14u;
    V98Plan best={0,0,0,0,24u+bytes,bytes};
    if(v<=1||v==UINT64_MAX||!(v&(v-1))||(short_imm(v)&&super_old_candidate(v)))goto done;
    /* Derive sparse candidates by subtracting a power, rather than
     * performing a 64x64 Cartesian search. Unsigned wrap is intentional. */
    for(unsigned a=0;a<64;a++){
        uint64_t x=UINT64_C(1)<<a;
        for(unsigned sub=0;sub<2;sub++){
            uint64_t y=sub?x-v:v-x;
            if(!y||(y&(y-1)))continue;
            unsigned b=(unsigned)__builtin_ctzll(y);
            v98_consider(reg,v,(V98Plan){1,a,b,sub,0,0},&best);
        }
    }
    for(unsigned a=0;a<4;a++)for(unsigned b=0;b<4;b++){
        v98_consider(reg,v,(V98Plan){2,a,b,0,0,0},&best);
        v98_consider(reg,v,(V98Plan){3,a,b,0,0,0},&best);
    }
done:
    *entry=(V98Cache){v,reg,1,best};return best;
}
static int v98_multiply(unsigned reg,uint64_t v){
    if(!eq_v98||!super_opt||!strength_reduce||mul_policy||reg==11||(reg&7)==4)return 0;
    V98Plan p=v98_select(reg,v);
    if(!p.kind)return 0;
    if(v98_residue(p)!=v)fail("V98 residue invariant");
    size_t first=n;v98_emit_plan(reg,p);
    unsigned bytes=(unsigned)(n-first);
    if(bytes>p.bytes)fail("V98 encoded size invariant");
    v98_emitted++;v98_old_bytes+=short_imm(v)?(v<=127||v>=UINT64_MAX-126?4u:7u):14u;
    v98_new_bytes+=bytes;
    return 1;
}
static int strength_imm(unsigned reg,Ins op,uint64_t v){
    if(op.arg!=U64)return 0;
    if(op.op==MUL){
        if(strength_mul(reg,v))return 1;
        if(!short_imm(v))return 0;
        rex(reg,reg);int small=v<=127||v>=UINT64_MAX-126;
        emit(small?0x6b:0x69);emit(0xc0|((reg&7)<<3)|(reg&7));imm(v,small?1:4);return 1;
    }
    if(op.op==ADD||op.op==SUB||op.op==XOR){
        if(!v)return 1;
        if(!short_imm(v))return 0;
        small_imm(reg,op.op==ADD?0:op.op==SUB?5:6,v);return 1;
    }
    return 0;
}
/* Conservative main-only LICM. At most one runtime-dependent u64
 * binary expression, using globally immutable source locals. All
 * declarations have executed before the hoist. The local bank's unused
 * register is disjoint from stack scratch and literal pool. No arrays
 * or calls in main; zero-trip hoisting is safe because arithmetic is
 * total and has no effect. Other shapes retain V28 unchanged. */
static size_t hoist_first;
static unsigned hoist_reg;
static int hoist_active;
static int invariant_match(size_t a,size_t b){
    return ir[a].op==LOAD&&ir[a+1].op==LOAD&&
        ir[a].arg==ir[b].arg&&ir[a+1].arg==ir[b+1].arg&&
        ir[a+2].op==ir[b+2].op&&ir[a+2].arg==ir[b+2].arg;
}
static void plan_hoist(int function){
    hoist_active=0;memset(legacy.hoist_at,0,legacy.count*sizeof(*legacy.hoist_at));
    if(function||!optimize||!hoist_invariants||narr||nv+np>=VMAX)return;
    unsigned mutable=0;size_t loop_end=0;
    for(size_t j=0;j<ni;j++){
        if(ir[j].op==CALL)return;
        if(j>=prefix&&ir[j].op==STORE)mutable|=1u<<ir[j].arg;
    }
    /* Verified expression interiors cannot be branch targets. Require
     * a backward JMP to a body boundary at or before the expression. */
    for(size_t j=prefix;j+2<ni;j++){
        if(ir[j].op!=LOAD||ir[j+1].op!=LOAD||!direct_binary(ir[j+2])||
           legacy.const_span[j]||(mutable&(1u<<ir[j].arg))||(mutable&(1u<<ir[j+1].arg)))continue;
        if(j>=loop_end){
            loop_end=0;
            for(size_t k=j+3;k<ni;k++)
                if(ir[k].op==JMP&&ir[k].arg<=j){loop_end=k;break;}
        }
        if(!loop_end)continue;
        hoist_first=j;hoist_reg=locals[nv+np];hoist_active=1;break;
    }
    if(!hoist_active)return;
    /* Every use after the single declaration boundary is dominated by
     * the initialization. Only match the same ordered operand pair. */
    for(size_t j=prefix;j+2<ni;j++)
        if(invariant_match(j,hoist_first))legacy.hoist_at[j]=1;
}
static void emit_hoist(void){
    mov(hoist_reg,locals[ir[hoist_first].arg]);
    pure_reg(ir[hoist_first+2],hoist_reg,locals[ir[hoist_first+1].arg]);
}
/* Local CSE for one repeated total u64 binary expression in each
 * verified postfix statement. Recompute at each statement entry, not
 * across stores or CFG edges. Main-only, no array/call/READ/MOD in
 * selected expression, spare register distinct from LICM and pool.
 * Entry offsets point at the cache initialization, including loop edges. */
static unsigned cse_reg;
static int cse_pair(size_t j,size_t end){
    return j+2<end&&ir[j].op==LOAD&&ir[j+1].op==LOAD&&direct_binary(ir[j+2])&&
           !legacy.const_span[j]&&!legacy.hoist_at[j];
}
static int cse_same(size_t a,size_t b){
    if(ir[a+2].op!=ir[b+2].op||ir[a+2].arg!=ir[b+2].arg)return 0;
    if(ir[a].arg==ir[b].arg&&ir[a+1].arg==ir[b+1].arg)return 1;
    return ir[a+2].op!=SUB&&ir[a].arg==ir[b+1].arg&&ir[a+1].arg==ir[b].arg;
}
static void plan_cse_statement(size_t start,size_t end){
    /* Bound candidate search cost; large statements use ordinary code. */
    if(end-start>128)return;
    for(size_t j=start;j+2<end;j++){
        if(!cse_pair(j,end))continue;
        size_t count=0;
        for(size_t k=j;k+2<end;k++)
            if(cse_pair(k,end)&&cse_same(j,k))count++;
        if(count<2)continue;
        legacy.cse_first[start]=j+1;
        for(size_t k=j;k+2<end;k++)
            if(cse_pair(k,end)&&cse_same(j,k))legacy.cse_at[k]=1;
        return;
    }
}
static void plan_cse(int function){
    memset(legacy.cse_first,0,legacy.count*sizeof(*legacy.cse_first));memset(legacy.cse_at,0,legacy.count*sizeof(*legacy.cse_at));
    size_t slot=nv+np+(hoist_active?1:0);
    if(function||!optimize||!common_expr||slot>=VMAX||narr)return;
    cse_reg=locals[slot];
    size_t start=prefix;int pure=1;
    for(size_t j=prefix;j<ni;j++){
        enum Op op=ir[j].op;
        if(op==STORE||op==WRITE||op==EXIT||op==RET||op==JZ||op==JMP||op==ASTORE||op==END_BODY){
            if(pure&&(op==STORE||op==WRITE||op==JZ))plan_cse_statement(start,j);
            start=j+1;pure=1;
        }else if(op!=ICON&&op!=BCON&&op!=LOAD&&op!=CAST&&!total_op(op))pure=0;
    }
}
static void emit_cse(size_t first){
    mov(cse_reg,locals[ir[first].arg]);
    pure_reg(ir[first+2],cse_reg,locals[ir[first+1].arg]);
}
/* Two independent pure u64 subtrees followed by a binary combine and
 * store. Issue both operand copies before the independent arithmetic;
 * use the final destination for the left result when it does not alias
 * any source operand. No effect, trap, flag dependency, or branch in
 * the matched expression. No expression-stack scratch is live at entry.
 * Existing whole-loop transforms, CSE, LICM and constant folding retain
 * priority. This is bounded local scheduling, not a general DAG scheduler. */
static size_t schedule_pair(size_t i){
    if(!optimize||!schedule_pairs||i<prefix||i+7>=ni)return 0;
    const Ins *b=ir+i;
    if(b[0].op!=LOAD||b[1].op!=LOAD||!direct_binary(b[2])||
       b[3].op!=LOAD||b[4].op!=LOAD||!direct_binary(b[5])||
       !direct_binary(b[6])||b[7].op!=STORE)return 0;
    size_t dst=b[7].arg;
    if(dst==b[0].arg||dst==b[1].arg||dst==b[3].arg||dst==b[4].arg)return 0;
    for(size_t j=i;j<i+8;j++)
        if(legacy.const_span[j]||legacy.hoist_at[j]||legacy.cse_at[j]||legacy.cse_first[j])return 0;
    unsigned out=locals[dst];
    mov(out,locals[b[0].arg]);mov(0,locals[b[3].arg]);
    pure_reg(b[2],out,locals[b[1].arg]);pure_reg(b[5],0,locals[b[4].arg]);
    pure_reg(b[6],out,0);
    return 8;
}
/* Strict pure loop:
 * t=a*b+c*d; s=s^t; a++; c++; i++ while i<limit.
 * All eight locals distinct. In Z/2^64, successive t values differ
 * by b+d. Compute the initial value and stride once, bulk-update
 * a,c,i, then consume the progression in groups of four and a tail.
 * Preserve t on zero-trip; otherwise t is the final consumed value.
 * No array, syscall, trap, call, or interior entry in the region. */
static void pair_lea(unsigned dst,unsigned base,unsigned scale){
    /* base is rax or rsi; index is rcx; scale is 1,2,4. */
    emit(0x48|((dst>>3)<<2));emit(0x8d);
    emit(((dst&7)<<3)|4);emit((scale<<6)|(1<<3)|base);
}
static int pair_increment(size_t *p,size_t end,uint64_t v){
    return match_ir(p,end,LOAD,v)&&match_ir(p,end,ICON,1)&&
           match_ir(p,end,ADD,U64)&&match_ir(p,end,STORE,v);
}
/* SSE2 is baseline on x86-64. Consume two independent pairs per
 * iteration with separate XOR accumulators. All vectors are transient
 * scratch, with no live XMM values crossing statement boundaries.
 * Entry: rax = first value, rcx = stride, rdx = positive count.
 * All source-local GPRs except t and s have already been settled. */
static void pair_vector_consume(unsigned tr,unsigned sr){
    /* Preserve exact last t, including unsigned wrap. */
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    mov(11,2);small_imm(11,4,3); /* scalar remainder */
    OP(0x48,0xc1,0xea,0x02); /* rdx = count / 4 */
    size_t no_groups=near_cond(0x84);
    mov(6,0);rr(0x01,6,1);
    xmm_from_gpr(0,0);xmm_from_gpr(1,6);xmm_rr(0x6c,0,1);
    mov(6,1);rr(0x01,6,1);xmm_splat(2,6);
    xmm_copy(1,0);xmm_rr(0xd4,1,2);xmm_rr(0xd4,2,2);
    xmm_rr(0xef,3,3);xmm_rr(0xef,4,4);
    size_t group=n;
    xmm_rr(0xef,3,0);xmm_rr(0xef,4,1);
    xmm_rr(0xd4,0,2);xmm_rr(0xd4,1,2);
    small_imm(2,5,1);size_t repeat=near_cond(0x85);patch_near(repeat,group);
    gpr_from_xmm(0,0);
    xmm_rr(0xef,3,4);xmm_copy(4,3);OP(0x66,0x0f,0x73,0xdc,0x08);
    xmm_rr(0xef,3,4);gpr_from_xmm(6,3);rr(0x31,sr,6);
    patch_near(no_groups,n);
    rr(0x85,11,11);size_t finished=near_cond(0x84);
    size_t tail=n;
    rr(0x31,sr,0);rr(0x01,0,1);small_imm(11,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(finished,n);
}
/* AVX2: two four-lane progressions, eight values per group.
 * Caller establishes CPUID/XGETBV support and a useful trip count.
 * All registers used here are scratch or explicitly settled locals. */
static void pair_avx2_consume(unsigned tr,unsigned sr){
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    mov(11,2);small_imm(11,4,7);
    OP(0x48,0xc1,0xea,0x03); /* count / 8, nonzero by guard */
    mov(6,0);rr(0x01,6,1);
    xmm_from_gpr(0,0);xmm_from_gpr(1,6);xmm_rr(0x6c,0,1);
    rr(0x01,6,1);xmm_from_gpr(1,6);
    rr(0x01,6,1);xmm_from_gpr(3,6);xmm_rr(0x6c,1,3);
    mov(6,1);rr(0x01,6,6);rr(0x01,6,6);xmm_from_gpr(2,6);
    vex(3,1,0,0);OP(0x38,0xc1,0x01); /* vinserti128 ymm0,ymm0,xmm1,1 */
    vex(2,1,0,0);OP(0x59,0xd2); /* vpbroadcastq ymm2,xmm2 */
    ymm_rr(0xd4,1,0,2);ymm_rr(0xd4,2,2,2);
    ymm_rr(0xef,3,3,3);ymm_rr(0xef,4,4,4);
    size_t group=n;
    ymm_rr(0xef,3,3,0);ymm_rr(0xef,4,4,1);
    ymm_rr(0xd4,0,0,2);ymm_rr(0xd4,1,1,2);
    small_imm(2,5,1);size_t repeat=near_cond(0x85);patch_near(repeat,group);
    ymm_rr(0xef,3,3,4);
    vex(3,1,0,0);OP(0x39,0xd9,0x01); /* vextracti128 xmm1,ymm3,1 */
    OP(0xc5,0xf8,0x77);
    gpr_from_xmm(0,0);
    xmm_rr(0xef,3,1);xmm_copy(4,3);OP(0x66,0x0f,0x73,0xdc,0x08);
    xmm_rr(0xef,3,4);gpr_from_xmm(6,3);rr(0x31,sr,6);
    rr(0x85,11,11);size_t finished=near_cond(0x84);
    size_t tail=n;
    rr(0x31,sr,0);rr(0x01,0,1);small_imm(11,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(finished,n);
}
/* AVX512F: two eight-lane vectors, sixteen values per group.
 * Both AVX2 and AVX512F/XCR0 feature bytes must be established.
 * Use only AVX512F operations (no optional DQ/BW/VL). */
static void pair_avx512_consume(unsigned tr,unsigned sr){
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    mov(11,2);small_imm(11,4,15);
    OP(0x48,0xc1,0xea,0x04); /* count / 16, nonzero by guard */
    mov(6,0);rr(0x01,6,1);
    xmm_from_gpr(0,0);xmm_from_gpr(1,6);xmm_rr(0x6c,0,1);
    rr(0x01,6,1);xmm_from_gpr(1,6);
    rr(0x01,6,1);xmm_from_gpr(3,6);xmm_rr(0x6c,1,3);
    mov(6,1);rr(0x01,6,6);rr(0x01,6,6);xmm_from_gpr(2,6);
    vex(3,1,0,0);OP(0x38,0xc1,0x01); /* low four values */
    vex(2,1,0,0);OP(0x59,0xd2);
    ymm_rr(0xd4,1,0,2); /* high four values */
    evex(3,1,0,0);OP(0x3a,0xc1,0x01); /* vinserti64x4 zmm0,zmm0,ymm1,1 */
    rr(0x01,6,6);evex(2,1,0,0);OP(0x7c,0xd6); /* broadcast 8*stride */
    zmm_rr(0xd4,1,0,2);zmm_rr(0xd4,2,2,2);
    zmm_rr(0xef,3,3,3);zmm_rr(0xef,4,4,4);
    size_t group=n;
    zmm_rr(0xef,3,3,0);zmm_rr(0xef,4,4,1);
    zmm_rr(0xd4,0,0,2);zmm_rr(0xd4,1,1,2);
    small_imm(2,5,1);size_t repeat=near_cond(0x85);patch_near(repeat,group);
    zmm_rr(0xef,3,3,4);
    evex(3,1,0,0);OP(0x3b,0xd9,0x01); /* extract high 256 to ymm1 */
    ymm_rr(0xef,3,3,1);
    vex(3,1,0,0);OP(0x39,0xd9,0x01); /* extract high 128 to xmm1 */
    OP(0xc5,0xf8,0x77);
    gpr_from_xmm(0,0);
    xmm_rr(0xef,3,1);xmm_copy(4,3);OP(0x66,0x0f,0x73,0xdc,0x08);
    xmm_rr(0xef,3,4);gpr_from_xmm(6,3);rr(0x31,sr,6);
    rr(0x85,11,11);size_t finished=near_cond(0x84);
    size_t tail=n;
    rr(0x31,sr,0);rr(0x01,0,1);small_imm(11,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(finished,n);
}
/* Inclusive XOR prefix 0..x, input RSI and output RDI. Scratch R11.
 * Unsigned overflow is intentional; prefix(UINT64_MAX)==0. */
static void pair_xor_prefix(void){
    mov(7,6);mov(11,6);small_imm(11,4,3);
    cmp_imm(11,0);size_t keep=near_cond(0x84);
    cmp_imm(11,1);size_t one=near_cond(0x84);
    cmp_imm(11,2);size_t plus=near_cond(0x84);
    constant(7,0);OP(0xe9);size_t done0=n;imm(0,4);
    patch_near(one,n);constant(7,1);OP(0xe9);size_t done1=n;imm(0,4);
    patch_near(plus,n);small_imm(7,0,1);
    patch_near(keep,n);patch_near(done0,n);patch_near(done1,n);
}
/* Constant-work XOR of a modular progression for stride zero or
 * +/- a power of two. Other strides fall through with RAX/RCX/RDX
 * unchanged. Entry count > 0. Final t is always original last value.
 * Reverse a negative progression, separate invariant low bits, and XOR
 * two inclusive prefixes of the shifted consecutive integers.
 * Projecting modulo 2^(64-shift) is equivalent to the final left shift;
 * a wrap through the entire u64 prefix has XOR zero. */
static void pair_closed_consume(unsigned tr,unsigned sr,size_t end){
    rr(0x85,1,1);size_t nonzero=near_cond(0x85);
    mov(tr,0);OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
    rr(0x31,sr,0);patch_near(even,n);jump(0,end);
    patch_near(nonzero,n);
    mov(6,1);small_imm(6,5,1);rr(0x85,6,1);
    size_t positive=near_cond(0x84);
    mov(6,1);OP(0x48,0xf7,0xde); /* negative stride magnitude */
    mov(7,6);small_imm(7,5,1);rr(0x85,7,6);
    size_t unsupported=near_cond(0x85);
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    mov(0,tr);mov(1,6);OP(0xe9);size_t shared=n;imm(0,4);
    patch_near(positive,n);
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    patch_near(shared,n);
    mov(7,1);small_imm(7,5,1);rr(0x21,7,0);
    OP(0xf6,0xc2,0x01);size_t skip_low=near_cond(0x84);
    rr(0x31,sr,7);patch_near(skip_low,n);
    OP(0x48,0x0f,0xbc,0xc9); /* bsf rcx,rcx; shift in CL */
    OP(0x48,0xd3,0xe8); /* shr rax,cl */
    mov(6,0);rr(0x01,6,2);small_imm(6,5,1);
    small_imm(0,5,1);
    pair_xor_prefix();mov(2,7);mov(6,0);pair_xor_prefix();
    rr(0x31,7,2);OP(0x48,0xd3,0xe7); /* shl rdi,cl */
    rr(0x31,sr,7);jump(0,end);
    patch_near(unsupported,n);
}
/* Bit j of XOR progression is parity(sum floor((a*i+b)/2^j)).
 * Euclidean floor-sum parity: extract a/m and b/m contributions,
 * then transpose the remaining lattice with n=(a*n+b)/m,
 * b=(a*n+b)%m and swap(a,m). Exact unsigned 128-bit numerator.
 * After reductions a,b<m, y<m*(n+1), hence quotient fits u64.
 * The next modulus is strictly smaller and nonzero.
 * Scratch stack slots 0..31 are expression spill slots, dead at d=0.
 * No local or timer slots are overwritten. Entry rax=first, rcx=stride,
 * rdx=count>0; source counters have already been settled. */
static void pair_floor_consume(unsigned tr,unsigned sr,size_t end){
    cmp_imm(2,1048576);size_t small=near_cond(0x82);
    mov(tr,2);small_imm(tr,5,1);multiply_reg(tr,1);rr(0x01,tr,0);
    if(v116_floor==15||v116_floor==16){
        /* XOR is invariant under reversal of the progression.
         * Preserve original final tr, counter, and live locals.
         * Reverse only if the unsigned stride is in the upper half.
         * No endpoint corrections in these modes. */
        rr(0x85,1,1);size_t positive=near_cond(0x89);
        mov(0,tr);OP(0x48,0xf7,0xd9);
        patch_near(positive,n);
    }
    stackmem(0x89,0,0);stackmem(0x89,1,8);stackmem(0x89,2,16);
    if(v116_floor>=8&&v116_floor!=15){
        /* For count even, let k=v2(count), v=v2(stride).
         * Modulo 2^(v+k), each reachable residue occurs an odd
         * number of times. XOR is zero for k>=2, and lowbit(stride)
         * for k==1. Stride zero also gives zero for even count.
         * Start at bit v+k; if it exceeds bit 63, no work remains.
         * Use only baseline x86-64 instructions; no ISA dispatch. */
        size_t odd=0,stride_guard=0;
        if(v116_floor>=16){
            /* Exact divisible count only. Unlike Adapt12, do not
             * round or emit endpoint-adjustment loops. */
            OP(0xf7,0xc2);imm(4095,4);
            odd=near_cond(0x85);
        }else if(v116_floor>=10){
            /* Round to the nearest multiple of 8 or 16; at most 4
             * or 8 endpoint corrections. Original tr and counters
             * stay live. The adjusted full u64 ring has XOR zero. */
            unsigned block=v116_floor==10?8:v116_floor==11?16:32;
            size_t legacy_guard=0,exact,remove;
            if(v116_floor>=12){
                /* There is exactly one multiple of 32 within 16
                 * terms (two on ties). Pick it; accept only if the
                 * adjusted count is divisible by 2^8 (or 2^12).
                 * Unsigned wrap to zero denotes full-ring XOR. */
                mov(11,2);small_imm(11,4,31);
                mov(0,2);rr(0x29,0,11);
                cmp_imm(11,16);size_t lower=near_cond(0x86);
                small_imm(0,0,32);patch_near(lower,n);
                rex(0,0);emit(0xf7);emit(0xc0);imm(v116_floor==12?255:4095,4);
                legacy_guard=near_cond(0x85);
                if(v116_floor>=14){
                    /* Bounded-stride cost guard: a large modulus
                     * may retain many Euclidean divisions even after
                     * skipping low planes. Accept small signed stride
                     * or a complete elimination of all 64 planes.
                     * Original first/stride/count are still intact. */
                    rr(0x85,0,0);size_t wrap=near_cond(0x84);
                    mov(6,0);OP(0x48,0xf7,0xde);rr(0x21,6,0);
                    mov(11,1);OP(0x49,0xf7,0xdb);rr(0x21,11,1);
                    mov(0,6);OP(0x49,0xf7,0xe3); /* mul r11; clobbers RDX */
                    stackmem(0x8b,2,16);
                    rr(0x85,0,0);size_t all_bits=near_cond(0x84);
                    mov(6,1);cmp_imm(6,65535);size_t small_pos=near_cond(0x86);
                    OP(0x48,0xf7,0xde);cmp_imm(6,65535);stride_guard=near_cond(0x87);
                    patch_near(wrap,n);patch_near(all_bits,n);patch_near(small_pos,n);
                }
            }
            mov(11,2);small_imm(11,4,block-1);
            rr(0x85,11,11);exact=near_cond(0x84);
            cmp_imm(11,block/2);remove=near_cond(0x86);
            constant(0,block);rr(0x29,0,11);mov(11,0);
            mov(6,2);multiply_reg(6,1);stackmem(0x03,6,0);
            size_t add_loop=n;
            rr(0x31,sr,6);rr(0x01,6,1);small_imm(2,0,1);
            small_imm(11,5,1);size_t add_again=near_cond(0x85);patch_near(add_again,add_loop);
            OP(0xe9);size_t adjusted=n;imm(0,4);
            patch_near(remove,n);mov(6,tr);
            size_t remove_loop=n;
            rr(0x31,sr,6);rr(0x29,6,1);small_imm(2,5,1);
            small_imm(11,5,1);size_t remove_again=near_cond(0x85);patch_near(remove_again,remove_loop);
            patch_near(adjusted,n);
            rr(0x85,2,2);jump(0x84,end);
            stackmem(0x89,2,16);patch_near(exact,n);
            if(v116_floor>=12){
                /* Reject before any mutation, using the original
                 * Euclidean bit-plane path with m=1. */
                odd=legacy_guard;
            }
        }else if(v116_floor==9){
            /* Odd count: remove its last term if n=1 mod 4, or
             * append the next term if n=3 mod 4. XOR is its own
             * inverse. Keep source locals and original final t intact.
             * The adjusted count is a multiple of four. If n+1
             * wraps, the full 2^64-term progression has XOR zero. */
            OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
            OP(0xf6,0xc2,0x02);size_t remove=near_cond(0x84);
            mov(6,2);multiply_reg(6,1);stackmem(0x03,6,0);
            rr(0x31,sr,6);small_imm(2,0,1);jump(0x84,end);
            OP(0xe9);size_t adjusted=n;imm(0,4);
            patch_near(remove,n);rr(0x31,sr,tr);small_imm(2,5,1);
            patch_near(adjusted,n);stackmem(0x89,2,16);
            patch_near(even,n);
        }else{OP(0xf6,0xc2,0x01);odd=near_cond(0x85);}
        mov(0,2);OP(0x48,0xf7,0xd8);rr(0x21,0,2); /* lowbit(count) */
        mov(6,1);OP(0x48,0xf7,0xde);rr(0x21,6,1); /* lowbit(stride) */
        cmp_imm(0,2);size_t not_two=near_cond(0x85);
        rr(0x31,sr,6);
        patch_near(not_two,n);
        OP(0x48,0xf7,0xe6); /* product of powers of two */
        rr(0x85,0,0);jump(0x84,end); /* zero iff overflow or stride=0 */
        if(v116_floor==8||v116_floor>=12){
            OP(0xe9);size_t start_ready=n;imm(0,4);
            patch_near(odd,n);if(stride_guard)patch_near(stride_guard,n);constant(0,1);
            patch_near(start_ready,n);
        }
    }else constant(0,1);
    stackmem(0x89,0,24);
    size_t bit=n;
    stackmem(0x8b,1,24);stackmem(0x8b,6,8);stackmem(0x8b,7,0);stackmem(0x8b,11,16);
    /* V116 first floor-sum step: m is exactly 2^j. The parity
     * of a/m or b/m is bit j; residues are AND(m-1).
     * The 128-bit y=a*n+b is divided by m with SHRD, preserving
     * the quotient/remainder and the original Euclidean invariant.
     * Later arbitrary moduli retain the proven legacy DIV path. */
    size_t initial_done=0,initial_enter=0;
    if((v116_floor && v116_floor<6)||(v116_floor==13&&v128_floor_mask)){
        if(v116_floor==3){
            /* Quotient-only ablation: legacy conditional reductions. */
            rr(0x39,6,1);size_t a_small=near_cond(0x82);
            mov(0,6);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(6,2);
            OP(0xa8,0x01);size_t a_even=near_cond(0x84);
            OP(0x41,0xf6,0xc3,0x02);size_t tri_even=near_cond(0x84);
            stackmem(0x33,sr,24);
            patch_near(a_small,n);patch_near(a_even,n);patch_near(tri_even,n);
            rr(0x39,7,1);size_t b_small=near_cond(0x82);
            mov(0,7);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(7,2);
            OP(0xa8,0x01);size_t b_even=near_cond(0x84);
            OP(0x41,0xf6,0xc3,0x01);size_t n_even=near_cond(0x84);
            stackmem(0x33,sr,24);
            patch_near(b_small,n);patch_near(b_even,n);patch_near(n_even,n);
        }else{
        if(v116_floor==4||v116_floor==5||(v116_floor==13&&v128_floor_mask)){
            /* Parity = ((n bit 1 ? a : 0) XOR (n bit 0 ? b : 0)) AND m.
             * No data-dependent branch or stack XOR in this first reduction. */
            rr(0x31,0,0);rr(0x31,2,2);
            OP(0x41,0xf6,0xc3,0x02);OP(0x48,0x0f,0x45,0xc6); /* cmovne rax,rsi */
            OP(0x41,0xf6,0xc3,0x01);OP(0x48,0x0f,0x45,0xd7); /* cmovne rdx,rdi */
            rr(0x31,0,2);rr(0x21,0,1);rr(0x31,sr,0);
        }else{
        rr(0x85,6,1);size_t a_even0=near_cond(0x84);
        OP(0x41,0xf6,0xc3,0x02);size_t tri_even0=near_cond(0x84);
        stackmem(0x33,sr,24);
        patch_near(a_even0,n);patch_near(tri_even0,n);
        rr(0x85,7,1);size_t b_even0=near_cond(0x84);
        OP(0x41,0xf6,0xc3,0x01);size_t n_even0=near_cond(0x84);
        stackmem(0x33,sr,24);
        patch_near(b_even0,n);patch_near(n_even0,n);
        }
        mov(0,1);small_imm(0,5,1);rr(0x21,6,0);rr(0x21,7,0);
        }
        mov(0,11);OP(0x48,0xf7,0xe6);
        rr(0x01,0,7);OP(0x48,0x83,0xd2,0x00);
        rr(0x85,2,2);size_t high0=near_cond(0x85);
        rr(0x39,0,1);initial_done=near_cond(0x82);
        patch_near(high0,n);
        if(v116_floor==2||v116_floor==5){
            /* Reduction-only ablation: keep original 128/64 quotient. */
            OP(0x48,0xf7,0xf1);mov(7,2);mov(11,0);
        }else{
            mov(11,1);small_imm(11,5,1);mov(7,0);rr(0x21,7,11);
            OP(0x48,0x0f,0xbc,0xc9); /* bsf rcx,rcx */
            OP(0x48,0x0f,0xad,0xd0); /* shrd rax,rdx,cl */
            mov(11,0);stackmem(0x8b,1,24);
        }
        OP(0x48,0x87,0xf1);
        OP(0xe9);initial_enter=n;imm(0,4);
        if(v116_floor<6)v116_sites++;
    }
    if(v116_floor>=6)v116_sites++;
    size_t euclid=n;
    if(initial_enter)patch_near(initial_enter,euclid);
    rr(0x39,6,1);size_t a_small=near_cond(0x82);
    if(v116_floor==6||v116_floor==7){
        /* a>=m. For a-m<m quotient is exactly one, including
         * near-UINT64_MAX inputs; never form 2*m. */
        mov(0,6);rr(0x29,0,1);rr(0x39,0,1);
        size_t general=near_cond(0x83);
        mov(6,0);constant(0,1);
        OP(0xe9);size_t reduced=n;imm(0,4);
        patch_near(general,n);
        mov(0,6);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(6,2);
        patch_near(reduced,n);
    }else{mov(0,6);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(6,2);}
    OP(0xa8,0x01);size_t a_even=near_cond(0x84);
    OP(0x41,0xf6,0xc3,0x02);size_t tri_even=near_cond(0x84);
    stackmem(0x33,sr,24);
    patch_near(a_small,n);patch_near(a_even,n);patch_near(tri_even,n);
    rr(0x39,7,1);size_t b_small=near_cond(0x82);
    if(v116_floor==7){
        mov(0,7);rr(0x29,0,1);rr(0x39,0,1);
        size_t general=near_cond(0x83);
        mov(7,0);constant(0,1);
        OP(0xe9);size_t reduced=n;imm(0,4);
        patch_near(general,n);
        mov(0,7);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(7,2);
        patch_near(reduced,n);
    }else{mov(0,7);rr(0x31,2,2);OP(0x48,0xf7,0xf1);mov(7,2);}
    OP(0xa8,0x01);size_t b_even=near_cond(0x84);
    OP(0x41,0xf6,0xc3,0x01);size_t n_even=near_cond(0x84);
    stackmem(0x33,sr,24);
    patch_near(b_small,n);patch_near(b_even,n);patch_near(n_even,n);
    mov(0,11);OP(0x48,0xf7,0xe6); /* mul rsi -> rdx:rax */
    rr(0x01,0,7);OP(0x48,0x83,0xd2,0x00); /* adc rdx,0 */
    rr(0x85,2,2);size_t high=near_cond(0x85);
    rr(0x39,0,1);size_t done=near_cond(0x82);
    patch_near(high,n);OP(0x48,0xf7,0xf1); /* div rcx */
    mov(11,0);mov(7,2);OP(0x48,0x87,0xf1); /* swap rcx,rsi */
    OP(0xe9);size_t again=n;imm(0,4);patch_near(again,euclid);
    patch_near(done,n);if(initial_done)patch_near(initial_done,n);
    stackmem(0x8b,0,24);rr(0x01,0,0);stackmem(0x89,0,24);
    size_t next=near_cond(0x85);patch_near(next,bit);
    jump(0,end);patch_near(small,n);
}
static size_t pair_progression_loop(size_t start,int function){
    if(!optimize||!schedule_pairs||!pair_loop_opt||start<prefix)return 0;
    size_t p=start;
    uint64_t idx,lim,end64,a,b,c,d,t,s;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni)return 0;
    if(!read_ir(&p,end,LOAD,&a)||!read_ir(&p,end,LOAD,&b)||
       !match_ir(&p,end,MUL,U64)||!read_ir(&p,end,LOAD,&c)||
       !read_ir(&p,end,LOAD,&d)||!match_ir(&p,end,MUL,U64)||
       !match_ir(&p,end,ADD,U64)||!read_ir(&p,end,STORE,&t)||
       !read_ir(&p,end,LOAD,&s)||!match_ir(&p,end,LOAD,t)||
       !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,STORE,s)||
       !pair_increment(&p,end,a)||!pair_increment(&p,end,c)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    uint64_t vars[]={idx,lim,a,b,c,d,t,s};unsigned seen=0;
    for(size_t j=0;j<8;j++){
        if(seen&(1u<<vars[j]))return 0;
        seen|=1u<<vars[j];
    }
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JMP||ir[j].op==JZ)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    if(pair_probe_only)return end-start;
    unsigned ic=locals[idx],nb=locals[lim],ar=locals[a],br=locals[b],
             cr=locals[c],dr=locals[d],tr=locals[t],sr=locals[s];
    rr(0x39,ic,nb);jump(0x83,end);
    mov(0,ar);multiply_reg(0,br);mov(6,cr);multiply_reg(6,dr);rr(0x01,0,6);
    mov(1,br);rr(0x01,1,dr);
    mov(2,nb);rr(0x29,2,ic);
    rr(0x01,ar,2);rr(0x01,cr,2);mov(ic,nb);
    if(!function&&pair_closed){
        int all_u64=1;
        for(size_t j=0;j<8;j++)if(local_types[vars[j]]!=U64)all_u64=0;
        if(all_u64)pair_closed_consume(tr,sr,end);
    }
    size_t floor_cold=0;
    if(!function&&pair_floor){
        int all_u64=1;
        for(size_t j=0;j<8;j++)if(local_types[vars[j]]!=U64)all_u64=0;
        if(all_u64){
            /* Keep the large Euclidean body out of the SIMD fallthrough.
             * Count and progression registers are still live on this edge. */
            if(regression_fix){cmp_imm(2,1048576);floor_cold=near_cond(0x83);}
            else pair_floor_consume(tr,sr,end);
        }
    }
    if(vectorize&&pair_simd){
        size_t scalar_small=0;
        if(pair_sse2_min>1){cmp_imm(2,pair_sse2_min);scalar_small=near_cond(0x82);}
        if(!function&&pair_avx2_main){
            size_t wide_done=0;
            if(avx512&&pair_avx512){
                OP(0x66,0x81,0xbc,0x24);imm(feature_offset(),4);imm(0x0101,2);
                size_t no_wide=near_cond(0x85);
                cmp_imm(2,pair_avx512_min);size_t short_wide=near_cond(0x82);
                pair_avx512_consume(tr,sr);OP(0xe9);wide_done=n;imm(0,4);
                patch_near(no_wide,n);patch_near(short_wide,n);
            }
            OP(0x80,0xbc,0x24);imm(feature_offset(),4);emit(0);size_t unsupported=near_cond(0x84);
            cmp_imm(2,pair_avx2_min);size_t short_loop=near_cond(0x82);
            pair_avx2_consume(tr,sr);OP(0xe9);size_t done=n;imm(0,4);
            patch_near(unsupported,n);patch_near(short_loop,n);
            pair_vector_consume(tr,sr);patch_near(done,n);
            if(wide_done)patch_near(wide_done,n);
        }else pair_vector_consume(tr,sr);
        if(!scalar_small){
            if(floor_cold){jump(0,end);patch_near(floor_cold,n);pair_floor_consume(tr,sr,end);}
            return end-start;
        }
        jump(0,end);patch_near(scalar_small,n);
    }
    cmp_imm(2,4);size_t to_tail=near_cond(0x82);
    size_t group=n;
    pair_lea(6,0,0); /* t1 = t0 + stride */
    pair_lea(7,0,1); /* t2 = t0 + 2*stride */
    pair_lea(tr,6,1); /* t3 = t1 + 2*stride */
    rr(0x31,6,0);rr(0x31,7,tr);rr(0x31,6,7);rr(0x31,sr,6);
    pair_lea(0,0,2); /* next t0 = t0 + 4*stride */
    small_imm(2,5,4);cmp_imm(2,4);
    size_t repeat=near_cond(0x83);patch_near(repeat,group);
    patch_near(to_tail,n);
    rr(0x85,2,2);size_t finished=near_cond(0x84);
    size_t tail=n;
    mov(tr,0);rr(0x31,sr,0);rr(0x01,0,1);small_imm(2,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(finished,n);
    if(floor_cold){jump(0,end);patch_near(floor_cold,n);pair_floor_consume(tr,sr,end);}
    return end-start;
}
/* Exact five-distinct-u64-local recurrence:
 * t=(t+a)^b; a=a+b; b=a-b; i++.
 * After one iteration (a',b')=(a+b,a) modulo 2^64.
 * Two iterations can rotate the physical roles without moves:
 * b+=a; t=(t+b)^a; a+=b.
 * Original register assignments are restored at every pair boundary;
 * odd tail saves old a. Zero-trip leaves all locals untouched.
 * No effect/trap or branch into the region interior. */
static int rotate_assignment(size_t *p,size_t end,uint64_t lhs,uint64_t rhs,enum Op op){
    return match_ir(p,end,LOAD,lhs)&&match_ir(p,end,LOAD,rhs)&&
           match_ir(p,end,op,U64)&&match_ir(p,end,STORE,lhs);
}
static size_t rotate_recurrence_loop(size_t start){
    if(!optimize||!rotate_loop_opt||!direct_regs||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,a,b;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni)return 0;
    if(!read_ir(&p,end,LOAD,&t)||!read_ir(&p,end,LOAD,&a)||
       !match_ir(&p,end,ADD,U64)||!match_ir(&p,end,STORE,t)||
       !match_ir(&p,end,LOAD,t)||!read_ir(&p,end,LOAD,&b)||
       !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,STORE,t)||
       !rotate_assignment(&p,end,a,b,ADD)||
       !match_ir(&p,end,LOAD,a)||!match_ir(&p,end,LOAD,b)||
       !match_ir(&p,end,SUB,U64)||!match_ir(&p,end,STORE,b)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    uint64_t vars[]={idx,lim,t,a,b};unsigned seen=0;
    for(size_t j=0;j<5;j++){
        if(seen&(1u<<vars[j]))return 0;
        seen|=1u<<vars[j];
        if(local_types[vars[j]]!=U64)return 0;
    }
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JMP||ir[j].op==JZ)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t],ar=locals[a],br=locals[b];
    rr(0x39,ic,nb);jump(0x83,end);
    mov(2,nb);rr(0x29,2,ic);mov(ic,nb);
    cmp_imm(2,2);size_t to_tail=near_cond(0x82);
    size_t group=n;
    rr(0x01,tr,ar);rr(0x31,tr,br);rr(0x01,br,ar);
    rr(0x01,tr,br);rr(0x31,tr,ar);rr(0x01,ar,br);
    small_imm(2,5,2);cmp_imm(2,2);
    size_t repeat=near_cond(0x83);patch_near(repeat,group);
    patch_near(to_tail,n);
    rr(0x85,2,2);size_t done=near_cond(0x84);
    rr(0x01,tr,ar);rr(0x31,tr,br);mov(0,ar);rr(0x01,ar,br);mov(br,0);
    patch_near(done,n);
    return end-start;
}
/* Main-only exact repeated-product recurrence:
 * t=(a*b)+((a*b)^t); a++; i++ while i<limit.
 * All five locals distinct u64. k(j)=a_initial*b+j*b mod 2^64.
 * Preserve ordered, noncommuting XOR/add state updates; only the
 * independent product sequence is reduced to induction. Two iterations
 * share a count branch. Bulk-update a/i; zero-trip preserves every local.
 * No effect, trap, call, or interior entry is possible in matched IR. */
static size_t repeated_progression_loop(size_t start){
    if(!optimize||!common_expr||!repeated_loop_opt||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,a,b,t;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni)return 0;
    if(!read_ir(&p,end,LOAD,&a)||!read_ir(&p,end,LOAD,&b)||
       !match_ir(&p,end,MUL,U64))return 0;
    uint64_t lhs,rhs;
    if(!read_ir(&p,end,LOAD,&lhs)||!read_ir(&p,end,LOAD,&rhs)||
       !((lhs==a&&rhs==b)||(lhs==b&&rhs==a))||
       !match_ir(&p,end,MUL,U64)||!read_ir(&p,end,LOAD,&t)||
       !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,ADD,U64)||
       !match_ir(&p,end,STORE,t)||!pair_increment(&p,end,a)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    uint64_t vars[]={idx,lim,a,b,t};unsigned seen=0;
    for(size_t j=0;j<5;j++){
        if(seen&(1u<<vars[j])||local_types[vars[j]]!=U64)return 0;
        seen|=1u<<vars[j];
    }
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JMP||ir[j].op==JZ)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],ar=locals[a],br=locals[b],tr=locals[t];
    rr(0x39,ic,nb);jump(0x83,end);
    mov(0,ar);multiply_reg(0,br);
    mov(2,nb);rr(0x29,2,ic);rr(0x01,ar,2);mov(ic,nb);
    mov(1,br);rr(0x01,1,br); /* stride for two iterations */
    cmp_imm(2,2);size_t to_tail=near_cond(0x82);
    size_t group=n;
    mov(6,0);rr(0x01,6,br); /* k1 independent of t */
    rr(0x31,tr,0);rr(0x01,tr,0);
    rr(0x31,tr,6);rr(0x01,tr,6);
    rr(0x01,0,1);small_imm(2,5,2);cmp_imm(2,2);
    size_t repeat=near_cond(0x83);patch_near(repeat,group);
    patch_near(to_tail,n);
    rr(0x85,2,2);size_t done=near_cond(0x84);
    rr(0x31,tr,0);rr(0x01,tr,0);
    patch_near(done,n);return end-start;
}
/* Main-only recurrence t=(t^key)*m+i; i++.
 * The key is a literal, proven constant subtree, direct invariant local,
 * or existing LICM result. Exact u64 arithmetic and strict region entry.
 * Four ordered updates retain state dependence, but precompute independent
 * counter operands and reduce loop control. A power-of-two multiplier up
 * to eight combines multiply+add in one LEA. Zero multiplier closes the
 * loop algebraically. No changes to source-visible locals on zero trip. */
static void dependency_lea(unsigned dst,unsigned base,unsigned index,unsigned scale,unsigned disp){
    /* All index registers are non-RSP, disp is 0..3. */
    emit(0x48|((dst>>3)<<2)|((index>>3)<<1)|(base>>3));emit(0x8d);
    unsigned mode=(disp||(base&7)==5)?0x40:0;
    emit(mode|((dst&7)<<3)|4);emit((scale<<6)|((index&7)<<3)|(base&7));
    if(mode)emit(disp);
}
static void dependency_step(unsigned tr,unsigned counter,uint64_t m){
    rr(0x31,tr,1);
    if(m==1||m==2||m==4||m==8){
        unsigned scale=m==1?0:m==2?1:m==4?2:3;
        dependency_lea(tr,counter,tr,scale,0);
    }else{
        Ins mul={MUL,U64,0};
        if(!strength_imm(tr,mul,m))fail("internal dependency multiplier");
        rr(0x01,tr,counter);
    }
}
/* For key 0 or 2^63, XOR equals addition modulo 2^64.
 * With odd multiplier m, m*key==key. The transition is
 * (t,i) -> (a*t+b*i+c, i+l), initially (m,1,key,1).
 * Composition squares (a,b,c,l) to
 * (a*a,a*b+b,a*c+b*l+c,2*l).
 * Exponentiate by unsigned iteration count. Guard before writing locals;
 * unsupported keys and short loops retain the original code, including
 * all prior ablations. Backedges target the ordinary fallback header
 * rather than repeatedly evaluating the dispatch guard. */
static void odd_affine_prefix(size_t start,size_t end,unsigned ic,unsigned nb,unsigned tr,
                              uint64_t m,int key_kind,unsigned key_reg,uint64_t key){
    if(!odd_affine||!(m&1)||(!key_kind&&key!=0&&key!=(UINT64_C(1)<<63)))return;
    rr(0x39,ic,nb);jump(0x83,end);
    mov(7,nb);rr(0x29,7,ic);
    cmp_imm(7,128);size_t short_count=near_cond(0x82);
    size_t unsupported=0;
    if(key_kind){
        mov(2,key_reg);mov(11,2);rr(0x01,11,11);
        rr(0x85,11,11);unsupported=near_cond(0x85);
    }else constant(2,key);
    constant(0,m);constant(1,1);constant(6,1);
    size_t loop=n;
    OP(0x40,0xf6,0xc7,0x01); /* test dil,1 */
    size_t skip_apply=near_cond(0x84);
    multiply_reg(tr,0);mov(11,1);multiply_reg(11,ic);
    rr(0x01,tr,11);rr(0x01,tr,2);rr(0x01,ic,6);
    patch_near(skip_apply,n);
    OP(0x48,0xd1,0xef); /* shr rdi,1 */
    jump(0x84,end);
    mov(11,1);multiply_reg(11,6);rr(0x01,11,2);
    multiply_reg(2,0);rr(0x01,2,11);
    mov(11,1);multiply_reg(1,0);rr(0x01,1,11);
    multiply_reg(0,0);rr(0x01,6,6);
    OP(0xe9);size_t repeat=n;imm(0,4);patch_near(repeat,loop);
    patch_near(short_count,n);if(unsupported)patch_near(unsupported,n);
    offsets[start]=n;
}
/* V126 restricted XOR affine-cycle prefix. For odd m the map
 * (t mod 16,i mod 16) is a permutation: invert the counter,
 * multiply by inverse odd m mod 16 and XOR key_low. It returns
 * to its initial state in at most 256 steps. On that cycle each
 * XOR is t+delta, delta=(low^key)-low in Z/(2^64).
 * Compose t'=A*t+B*i+C, i'=i+D, then square/apply the cycle.
 * Empty expression stack slots 0..72 hold only private temporaries.
 * The existing scalar/odd/even paths remain unchanged on rejection. */
static void v126_phase_prefix(size_t start,size_t end,unsigned ic,unsigned nb,unsigned tr,
                             uint64_t m,int key_kind,unsigned key_reg,uint64_t key){
    const uint64_t allowed=UINT64_C(0x800000000000000f);
    if(!v126_xor_phase||!direct_regs||!(m&1)||
       (bench_kernel&&timer_end>start&&timer_end<end)||
       (!key_kind&&((key&~allowed)||!(key&15))))return;
    rr(0x39,ic,nb);jump(0x83,end);
    mov(7,nb);rr(0x29,7,ic);cmp_imm(7,1024);size_t short_count=near_cond(0x82);
    if(key_kind)mov(2,key_reg);else constant(2,key);
    constant(0,~allowed);rr(0x85,2,0);size_t other=near_cond(0x85);
    mov(0,2);small_imm(0,4,15);size_t no_low=near_cond(0x84);
    stackmem(0x89,2,0);
    mov(6,tr);small_imm(6,4,15);stackmem(0x89,6,8);
    mov(1,ic);small_imm(1,4,15);stackmem(0x89,1,16);
    constant(0,1);stackmem(0x89,0,24);
    constant(0,0);stackmem(0x89,0,32);stackmem(0x89,0,40);constant(7,0);
    constant(11,m);
    size_t loop=n;
    mov(0,6);stackmem(0x33,0,0);mov(2,0);rr(0x29,2,6);multiply_reg(2,11);
    multiply_reg(0,11);rr(0x01,0,1);small_imm(0,4,15);mov(6,0);
    stackmem(0x8b,0,40);multiply_reg(0,11);rr(0x01,0,7);rr(0x01,0,2);stackmem(0x89,0,40);
    stackmem(0x8b,0,32);multiply_reg(0,11);small_imm(0,0,1);stackmem(0x89,0,32);
    stackmem(0x8b,0,24);multiply_reg(0,11);stackmem(0x89,0,24);
    small_imm(7,0,1);small_imm(1,0,1);small_imm(1,4,15);
    stackmem(0x3b,6,8);size_t repeat=near_cond(0x85);patch_near(repeat,loop);
    stackmem(0x3b,1,16);repeat=near_cond(0x85);patch_near(repeat,loop);
    mov(0,nb);rr(0x29,0,ic);OP(0x31,0xd2,0x48,0xf7,0xf7); /* div rdi */
    stackmem(0x89,2,72);mov(2,0);
    stackmem(0x8b,0,24);stackmem(0x8b,1,32);stackmem(0x8b,6,40);
    /* RAX=A, RCX=B, RSI=C, RDI=D, RDX=cycle count. */
    loop=n;
    OP(0xf6,0xc2,1);size_t skip=near_cond(0x84);
    multiply_reg(tr,0);mov(11,1);multiply_reg(11,ic);rr(0x01,tr,11);rr(0x01,tr,6);rr(0x01,ic,7);
    patch_near(skip,n);
    OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
    mov(11,1);multiply_reg(11,7);rr(0x01,11,6);multiply_reg(6,0);rr(0x01,6,11);
    mov(11,1);multiply_reg(1,0);rr(0x01,1,11);multiply_reg(0,0);rr(0x01,7,7);
    emit(0xe9);size_t back=n;imm(0,4);patch_near(back,loop);
    patch_near(done,n);stackmem(0x8b,2,72);rr(0x85,2,2);jump(0x84,end);
    stackmem(0x8b,1,0);constant(0,m);
    loop=n;rr(0x31,tr,1);multiply_reg(tr,0);rr(0x01,tr,ic);small_imm(ic,0,1);small_imm(2,5,1);
    repeat=near_cond(0x85);patch_near(repeat,loop);jump(0,end);
    patch_near(no_low,n);patch_near(other,n);patch_near(short_count,n);
    offsets[start]=n;v126_xor_phase_sites++;
}
static size_t dependency_recurrence(size_t start){
    if(!optimize||!strength_reduce||(!dependency_loop&&!recurrence_even&&!odd_affine&&!v126_xor_phase)||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,m,key=0;
    int key_kind=0;unsigned key_reg=0;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim)return 0;
    if(!read_ir(&p,end,LOAD,&t)||t==idx||t==lim)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64)return 0;
    if(p>=end)return 0;
    if(legacy.const_span[p]&&legacy.const_span[p]<=end-p){key=legacy.const_value[p];p+=legacy.const_span[p];}
    else if(legacy.hoist_at[p]&&hoist_active&&p+3<=end){key_kind=1;key_reg=hoist_reg;p+=3;}
    else if(ir[p].op==ICON){key=ir[p++].arg;}
    else if(ir[p].op==LOAD){
        uint64_t v=ir[p++].arg;
        if(v==idx||v==t||local_types[v]!=U64)return 0;
        key_kind=1;key_reg=locals[v];
    }else return 0;
    if(!match_ir(&p,end,XOR,U64)||!read_ir(&p,end,ICON,&m)||
       !match_ir(&p,end,MUL,U64)||!match_ir(&p,end,LOAD,idx)||
       !match_ir(&p,end,ADD,U64)||!match_ir(&p,end,STORE,t)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    /* Reject non-fusible multipliers. V45 initial hosted evidence showed
     * regressions on 3/45/81 and masked inherited superoptimizer ablation.
     * Keep their accepted V44 lowering byte-for-byte. */
    int legacy=(m==0||m==1||m==2||m==4||m==8);
    /* Independent V52 pass: preserve V45/V51 ablation scope and keep
     * the legacy multiplier path byte-identical. Odd multipliers are
     * not contractions. Every nonzero even u64 has 1..63 trailing zeros. */
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t];
    if(m&1){odd_affine_prefix(start,end,ic,nb,tr,m,key_kind,key_reg,key);
        v126_phase_prefix(start,end,ic,nb,tr,m,key_kind,key_reg,key);}
    if(legacy?!dependency_loop:(!recurrence_even||(m&1)))return 0;
    rr(0x39,ic,nb);jump(0x83,end);
    if(!m){mov(tr,nb);small_imm(tr,5,1);mov(ic,nb);return end-start;}
    if(key_kind)mov(1,key_reg);else constant(1,key);
    mov(2,nb);rr(0x29,2,ic);
    if(!legacy){
        unsigned shift=0;uint64_t odd=m;
        while(!(odd&1)){odd>>=1;shift++;}
        unsigned window=(64+shift-1)/shift;
        cmp_imm(2,window);size_t short_window=near_cond(0x86);
        mov(ic,nb);small_imm(ic,5,window);constant(2,window);constant(tr,0);
        patch_near(short_window,n);
        /* m = odd*2^shift. An odd factor preserves the established
         * congruence; the power of two raises its exponent by shift.
         * Load the full-width multiplier once, then use wrapping IMUL.
         * rax/rcx/rdx are scratch; all source locals are disjoint. */
        constant(0,m);
        size_t loop=n;
        rr(0x31,tr,1);multiply_reg(tr,0);rr(0x01,tr,ic);
        small_imm(ic,0,1);small_imm(2,5,1);
        size_t again=near_cond(0x85);patch_near(again,loop);
        return end-start;
    }
    /* For F_i(x)=(x XOR key)*2^k+i modulo 2^64, congruence
     * modulo 2^j implies congruence modulo 2^min(64,j+k) after F.
     * Thus a suffix of ceil(64/k) updates erases every bit of the
     * incoming state, for any original state, key and counter.
     * Only the matched pure loop writes t/i; key and limit invariant.
     * Preserve zero-trip and short loops exactly. No new ISA required.
     * Unsigned count guard proves limit-window >= original index. */
    if(recurrence_window&&(m==2||m==4||m==8)){
        uint64_t window=m==2?64:m==4?32:22;
        cmp_imm(2,window);size_t short_window=near_cond(0x86);
        mov(ic,nb);small_imm(ic,5,window);
        constant(2,window);constant(tr,0);
        patch_near(short_window,n);
    }
    cmp_imm(2,4);size_t to_tail=near_cond(0x82);
    size_t group=n;
    /* Independent LEA counter operands (disp8, no index). */
    for(unsigned j=1;j<=3;j++){
        unsigned out=j==1?6:j==2?7:11;
        rex(out,ic);emit(0x8d);emit(0x40|((out&7)<<3)|(ic&7));
        if((ic&7)==4)emit(0x24);
        emit(j);
    }
    dependency_step(tr,ic,m);dependency_step(tr,6,m);
    dependency_step(tr,7,m);dependency_step(tr,11,m);
    small_imm(ic,0,4);small_imm(2,5,4);cmp_imm(2,4);
    size_t repeat=near_cond(0x83);patch_near(repeat,group);
    patch_near(to_tail,n);
    rr(0x85,2,2);size_t done=near_cond(0x84);
    size_t tail=n;
    dependency_step(tr,ic,m);small_imm(ic,0,1);small_imm(2,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(done,n);
    return end-start;
}
/* Bounded left-associated register-only assignment chain.
 * At entry the verified expression stack is empty. No call, trap, I/O,
 * memory, constants, narrow intermediate, or control flow is consumed.
 * If the destination occurs as a later RHS, early writes would destroy
 * its original value, so retain the original lowering in that case.
 * A local appearing only as the first LOAD can safely be updated in place.
 * Existing LICM/CSE/constant and whole-loop transforms keep priority.
 * No change to allocation of persistent locals or calling convention. */
static size_t register_assignment_chain(size_t start){
    if(!optimize||!direct_regs||!register_chain||start<prefix||start>=ni||
       ir[start].op!=LOAD)return 0;
    size_t p=start+1,operations=0;
    while(p+1<ni&&operations<32&&ir[p].op==LOAD&&direct_binary(ir[p+1])){
        p+=2;operations++;
    }
    if(operations<3||p>=ni||ir[p].op!=STORE)return 0;
    size_t dst=ir[p].arg;
    for(size_t j=start+1;j<p;j+=2)if(ir[j].arg==dst)return 0;
    for(size_t j=start;j<=p;j++)
        if(legacy.const_span[j]||legacy.hoist_at[j]||legacy.cse_at[j]||legacy.cse_first[j]||legacy.dead_span[j])return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<=p)return 0;
    unsigned out=locals[dst];
    mov(out,locals[ir[start].arg]);
    for(size_t j=start+1;j<p;j+=2)pure_reg(ir[j+1],out,locals[ir[j].arg]);
    return p-start+1;
}
/* Within one verified pure assignment, reuse the same array element
 * for 2..8 ordered arithmetic operations. No store, call, I/O or other
 * intervening effect can change the array or index. A single bounds
 * check is equivalent to repeated checks of the unchanged index.
 * First LOAD's state may alias the index: defer destination update
 * until after the one memory load. No persistent register allocation.
 * Existing whole-loop and expression optimizations keep priority. */
static size_t array_read_chain(size_t start){
    if(!optimize||!direct_regs||!compact_mem||!array_reuse||virtual_main||
       start<prefix||start+7>=ni||ir[start].op!=LOAD)return 0;
    size_t p=start+1,terms=0;
    Ins ix=ir[p];
    if((ix.op!=LOAD&&ix.op!=ICON)||ir[p+1].op!=ALOAD)return 0;
    size_t a=ir[p+1].arg;
    if(ix.op==ICON&&ix.arg>=arrays[a].length)return 0;
    while(p+2<ni&&terms<8&&ir[p].op==ix.op&&ir[p].arg==ix.arg&&
          ir[p+1].op==ALOAD&&ir[p+1].arg==a&&direct_binary(ir[p+2])){
        terms++;p+=3;
    }
    if(terms<2||p>=ni||ir[p].op!=STORE||ir[p].arg!=ir[start].arg)return 0;
    for(size_t j=start;j<=p;j++)
        if(legacy.const_span[j]||legacy.hoist_at[j]||legacy.cse_at[j]||legacy.cse_first[j]||legacy.dead_span[j])return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<=p)return 0;
    unsigned out=locals[ir[start].arg];
    if(ix.op==ICON)stackmem(0x8b,11,arrays[a].offset+ix.arg*8);
    else{
        unsigned index=locals[ix.arg];
        if(!legacy.proven_index[start+2])array_guard(index,a);
        arraymem(0x8b,11,index,a);
    }
    for(size_t j=start+3;j<p;j+=3)pure_reg(ir[j],out,11);
    return p-start+1;
}
/* Exact invariant-cell hash loop: t=(t XOR a[k])*m; i++.
 * All source locals other than t/i and the array are invariant.
 * Check zero-trip before the array guard, and perform the one potentially
 * trapping load before settling counter/state, even for m=0.
 * Other keys/odd factors use a bounded unroll, not a speculative identity.
 * Even factors erase incoming state after ceil(64/ctz(m)) updates.
 * Odd m with cell=0 or 2^63 is equivalent to multiplication by m^count
 * and one conditional XOR, since odd multiplication preserves bit 63.
 * No alias to modified counter/state and no branch into the body. */
/* Restore accepted unary coefficient synthesis for the measured x45
 * dependency chain. This uses no scratch register (r11 holds the cell).
 * Other multipliers remain V55 byte-identical in the serial path. */
static void hash_serial_step(unsigned tr,uint64_t m){
    rr(0x31,tr,11);
    if(regression_fix&&m==45&&super_opt){
        if(!strength_mul(tr,m))multiply_reg(tr,1);
    }else multiply_reg(tr,1);
}
static size_t invariant_hash_loop(size_t start){
    if(!optimize||!hash_loop||!strength_reduce||!direct_regs||!compact_mem||
       !hoist_invariants||virtual_main||start<prefix||!narr)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,a,m;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||!read_ir(&p,end,LOAD,&t)||t==idx||t==lim||p>=end)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64)return 0;
    Ins ix=ir[p++];
    if(ix.op!=LOAD&&ix.op!=ICON)return 0;
    if(ix.op==LOAD&&(ix.arg==idx||ix.arg==t||local_types[ix.arg]!=U64))return 0;
    if(!read_ir(&p,end,ALOAD,&a)||!match_ir(&p,end,XOR,U64)||
       !read_ir(&p,end,ICON,&m)||!match_ir(&p,end,MUL,U64)||
       !match_ir(&p,end,STORE,t)||!pair_increment(&p,end,idx)||
       !match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(ix.op==ICON&&ix.arg>=arrays[a].length)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t];
    rr(0x39,ic,nb);jump(0x83,end);
    if(ix.op==ICON)stackmem(0x8b,11,arrays[a].offset+ix.arg*8);
    else{unsigned irg=locals[ix.arg];array_guard(irg,a);arraymem(0x8b,11,irg,a);}
    mov(2,nb);rr(0x29,2,ic);mov(ic,nb);
    if(m==0){constant(tr,0);return end-start;}
    if(m==1){
        OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
        rr(0x31,tr,11);patch_near(even,n);return end-start;
    }
    constant(1,m);
    if(!(m&1)){
        unsigned shift=0;uint64_t q=m;
        while(!(q&1)){shift++;q>>=1;}
        unsigned window=(64+shift-1)/shift;
        cmp_imm(2,window);size_t short_window=near_cond(0x86);
        constant(tr,0);constant(2,window);patch_near(short_window,n);
    }else{
        cmp_imm(2,128);size_t short_count=near_cond(0x82);
        mov(0,11);rr(0x01,0,0);size_t other_key=near_cond(0x85);
        OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
        rr(0x31,tr,11);patch_near(even,n);
        size_t power=n;
        OP(0xf6,0xc2,0x01);size_t skip=near_cond(0x84);
        multiply_reg(tr,1);patch_near(skip,n);
        OP(0x48,0xd1,0xea);jump(0x84,end);
        multiply_reg(1,1);OP(0xe9);size_t again=n;imm(0,4);patch_near(again,power);
        patch_near(short_count,n);patch_near(other_key,n);
    }
    cmp_imm(2,4);size_t short_loop=near_cond(0x82);
    size_t group=n;
    for(unsigned j=0;j<4;j++)hash_serial_step(tr,m);
    small_imm(2,5,4);cmp_imm(2,4);
    size_t again=near_cond(0x83);patch_near(again,group);
    patch_near(short_loop,n);
    rr(0x85,2,2);size_t done=near_cond(0x84);
    size_t tail=n;hash_serial_step(tr,m);small_imm(2,5,1);
    size_t next=near_cond(0x85);patch_near(next,tail);patch_near(done,n);
    return end-start;
}
/* Exact invariant-cell reduction, main-only, unsigned wrapping u64.
 * while i<n: t=t OP a[k]; i=i+1
 * No stores, calls, effects or interior entries in the matched body.
 * The index and array cannot change. Check positive trip count BEFORE
 * the only load, preserving zero-trip behavior and bounds exit 76.
 * For ADD/SUB use count*cell, XOR uses count parity, MUL uses power.
 * Original counter settles to n only after the successful load. */
static size_t invariant_cell_loop(size_t start){
    if(!optimize||!invariant_cell||!hoist_invariants||!direct_regs||
       !compact_mem||virtual_main||!narr||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,a;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||!read_ir(&p,end,LOAD,&t)||t==idx||t==lim||p>=end)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64)return 0;
    Ins ix=ir[p++];
    if(ix.op!=LOAD&&ix.op!=ICON)return 0;
    if(ix.op==LOAD&&(ix.arg==idx||ix.arg==t||local_types[ix.arg]!=U64))return 0;
    if(!read_ir(&p,end,ALOAD,&a)||p>=end)return 0;
    Ins op=ir[p++];
    if(!direct_binary(op)||!match_ir(&p,end,STORE,t)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(ix.op==ICON&&ix.arg>=arrays[a].length)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t];
    rr(0x39,ic,nb);jump(0x83,end);
    if(ix.op==ICON)stackmem(0x8b,11,arrays[a].offset+ix.arg*8);
    else{unsigned index=locals[ix.arg];array_guard(index,a);arraymem(0x8b,11,index,a);}
    mov(2,nb);rr(0x29,2,ic);mov(ic,nb);
    if(op.op==ADD||op.op==SUB){
        multiply_reg(11,2);rr(op.op==ADD?0x01:0x29,tr,11);
    }else if(op.op==XOR){
        OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
        rr(0x31,tr,11);patch_near(even,n);
    }else{
        size_t power=n;
        OP(0xf6,0xc2,0x01);size_t skip=near_cond(0x84);
        multiply_reg(tr,11);patch_near(skip,n);
        OP(0x48,0xd1,0xea);jump(0x84,end);
        multiply_reg(11,11);OP(0xe9);size_t again=n;imm(0,4);patch_near(again,power);
    }
    return end-start;
}
/* Read-only contiguous dynamic-bound ADD/XOR reduction. Four independent
 * accumulators per vector group; count is RDX, index and accumulator are
 * distinct source locals. Runtime bound checked after zero-trip guard.
 * If a nonempty loop exceeds array length, its only observable result
 * is exit 76: private reads and local assignments cannot escape.
 * No speculative memory accesses beyond the last full group. */
static void dynamic_reduce_group(unsigned ic,unsigned sum,size_t a,unsigned lanes,unsigned op){
    unsigned chunk=4*lanes;
    size_t no_feature=0;
    if(lanes==8){
        OP(0x66,0x81,0xbc,0x24);imm(feature_offset(),4);imm(0x0101,2);
        no_feature=near_cond(0x85);
    }else if(lanes==4){
        OP(0x80,0xbc,0x24);imm(feature_offset(),4);emit(0);no_feature=near_cond(0x84);
    }
    cmp_imm(2,chunk);size_t short_group=near_cond(0x82);
    for(unsigned k=3;k<=6;k++){
        if(lanes==8)zmm_rr(0xef,k,k,k);
        else if(lanes==4)ymm_rr(0xef,k,k,k);
        else xmm_rr(0xef,k,k);
    }
    size_t loop=n;
    for(unsigned k=0;k<4;k++){
        size_t disp=arrays[a].offset+8*lanes*k;
        if(lanes==8){zmm_mem(0x6f,0,ic,disp);zmm_rr(op,3+k,3+k,0);}
        else if(lanes==4){ymm_mem(0x6f,0,ic,disp);ymm_rr(op,3+k,3+k,0);}
        else{xmm_mem(0x6f,0,ic,disp);xmm_rr(op,3+k,0);}
    }
    add_imm(ic,chunk);small_imm(2,5,chunk);cmp_imm(2,chunk);
    size_t repeat=near_cond(0x83);patch_near(repeat,loop);
    if(lanes==8){
        zmm_rr(op,3,3,4);zmm_rr(op,5,5,6);zmm_rr(op,3,3,5);
        evex(3,1,0,0);OP(0x3b,0xd8,0x01);
        ymm_rr(op,3,3,0);
    }else if(lanes==4){
        ymm_rr(op,3,3,4);ymm_rr(op,5,5,6);ymm_rr(op,3,3,5);
    }else{
        xmm_rr(op,3,4);xmm_rr(op,5,6);xmm_rr(op,3,5);
    }
    if(lanes>=4){
        vex(3,1,0,0);OP(0x39,0xd8,0x01);
        OP(0xc5,0xf8,0x77);xmm_rr(op,3,0);
    }
    xmm_copy(0,3);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(op,3,0);
    gpr_from_xmm(0,3);rr(op==0xd4?0x01:0x31,sum,0);
    patch_near(short_group,n);
    if(no_feature)patch_near(no_feature,n);
}
/* V93: choose a width by remaining trip count and runtime ISA state.
 * Consume the residual full vectors in the same accumulator bank before
 * reducing horizontally; no repeated initialization or horizontal folds.
 * Use one-vector tail only after the selected width passes its threshold.
 * All loads stay within the checked remaining count. */
static void v93_vector_load(unsigned lanes,unsigned ic,size_t disp,unsigned op,unsigned acc){
    if(lanes==8){zmm_mem(0x6f,0,ic,disp);zmm_rr(op,acc,acc,0);}
    else if(lanes==4){ymm_mem(0x6f,0,ic,disp);ymm_rr(op,acc,acc,0);}
    else{xmm_mem(0x6f,0,ic,disp);xmm_rr(op,acc,0);}
}
static void v93_reduce_group(unsigned ic,unsigned sum,size_t a,unsigned lanes,unsigned op,uint64_t minimum){
    unsigned chunk=4*lanes;
    if(minimum>arrays[a].length)return;
    size_t no_feature=0;
    if(lanes==8){
        OP(0x66,0x81,0xbc,0x24);imm(feature_offset(),4);imm(0x0101,2);
        no_feature=near_cond(0x85);
    }else if(lanes==4){
        OP(0x80,0xbc,0x24);imm(feature_offset(),4);emit(0);no_feature=near_cond(0x84);
    }
    cmp_imm(2,minimum);size_t short_group=near_cond(0x82);
    for(unsigned k=3;k<=6;k++){
        if(lanes==8)zmm_rr(0xef,k,k,k);
        else if(lanes==4)ymm_rr(0xef,k,k,k);
        else xmm_rr(0xef,k,k);
    }
    cmp_imm(2,chunk);size_t short_main=near_cond(0x82);
    size_t loop=n;
    for(unsigned k=0;k<4;k++)v93_vector_load(lanes,ic,arrays[a].offset+8*lanes*k,op,3+k);
    add_imm(ic,chunk);small_imm(2,5,chunk);cmp_imm(2,chunk);
    size_t repeat=near_cond(0x83);patch_near(repeat,loop);
    patch_near(short_main,n);
    cmp_imm(2,lanes);size_t short_tail=near_cond(0x82);
    size_t tail=n;
    v93_vector_load(lanes,ic,arrays[a].offset,op,3);
    add_imm(ic,lanes);small_imm(2,5,lanes);cmp_imm(2,lanes);
    size_t again=near_cond(0x83);patch_near(again,tail);
    patch_near(short_tail,n);
    if(lanes==8){
        zmm_rr(op,3,3,4);zmm_rr(op,5,5,6);zmm_rr(op,3,3,5);
        evex(3,1,0,0);OP(0x3b,0xd8,0x01);ymm_rr(op,3,3,0);
    }else if(lanes==4){
        ymm_rr(op,3,3,4);ymm_rr(op,5,5,6);ymm_rr(op,3,3,5);
    }else{
        xmm_rr(op,3,4);xmm_rr(op,5,6);xmm_rr(op,3,5);
    }
    if(lanes>=4){
        vex(3,1,0,0);OP(0x39,0xd8,0x01);OP(0xc5,0xf8,0x77);xmm_rr(op,3,0);
    }
    xmm_copy(0,3);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(op,3,0);
    gpr_from_xmm(0,3);rr(op==0xd4?0x01:0x31,sum,0);
    patch_near(short_group,n);if(no_feature)patch_near(no_feature,n);
}
/* V94: two read-only associative reductions, either in one source
 * loop or two consecutive zero-start loops with identical bounds.
 * No source writes except distinct accumulator/index locals.
 * All arithmetic is modulo 2^64. The same array load can feed both
 * reductions; no speculative memory reads, no aliasing assumption. */
typedef struct {uint64_t idx,total[2],array[2];Ins bound;enum Op op[2];size_t end;unsigned count;} V94Loop;
static int v94_body(size_t *p,size_t end,V94Loop *v,unsigned k){
    if(!read_ir(p,end,LOAD,&v->total[k])||!match_ir(p,end,LOAD,v->idx)||
       !read_ir(p,end,ALOAD,&v->array[k])||*p>=end)return 0;
    Ins x=ir[(*p)++];v->op[k]=x.op;
    return x.arg==U64&&(x.op==ADD||x.op==XOR)&&match_ir(p,end,STORE,v->total[k]);
}
static int v94_match(size_t start,V94Loop *v){
    size_t p=start;uint64_t end;
    memset(v,0,sizeof(*v));
    if(!read_ir(&p,ni,LOAD,&v->idx)||p>=ni)return 0;
    v->bound=ir[p++];
    if((v->bound.op!=LOAD&&v->bound.op!=ICON)||!match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end)||
       end>=ni||end<=p)return 0;
    v->end=(size_t)end;
    if(!v94_body(&p,end,v,0))return 0;
    size_t next=p;v->count=1;
    if(v94_body(&p,end,v,1))v->count=2;else p=next;
    return pair_increment(&p,end,v->idx)&&match_ir(&p,end,JMP,start)&&p==end;
}
static void v94_load(unsigned lanes,unsigned reg,unsigned ic,size_t disp){
    if(lanes==8)zmm_mem(0x6f,reg,ic,disp);
    else if(lanes==4)ymm_mem(0x6f,reg,ic,disp);
    else xmm_mem(0x6f,reg,ic,disp);
}
static void v94_combine(unsigned lanes,unsigned op,unsigned dst,unsigned src){
    if(lanes==8)zmm_rr(op,dst,dst,src);
    else if(lanes==4)ymm_rr(op,dst,dst,src);
    else xmm_rr(op,dst,src);
}
static void v94_pair_load(const V94Loop *v,unsigned lanes,unsigned ic,unsigned offset,unsigned k){
    v94_load(lanes,0,ic,arrays[v->array[0]].offset+offset);
    v94_combine(lanes,v->op[0]==ADD?0xd4:0xef,3+k,0);
    if(v->array[0]!=v->array[1])v94_load(lanes,0,ic,arrays[v->array[1]].offset+offset);
    v94_combine(lanes,v->op[1]==ADD?0xd4:0xef,5+k,0);
}
static void v94_group(const V94Loop *v,unsigned lanes,unsigned ic,unsigned minlen,uint64_t minimum){
    if(minimum>minlen)return;
    unsigned chunk=lanes*2,ops[2]={v->op[0]==ADD?0xd4:0xef,v->op[1]==ADD?0xd4:0xef};
    size_t feature=0;
    if(lanes==8){OP(0x66,0x81,0xbc,0x24);imm(feature_offset(),4);imm(0x0101,2);feature=near_cond(0x85);}
    else if(lanes==4){OP(0x80,0xbc,0x24);imm(feature_offset(),4);emit(0);feature=near_cond(0x84);}
    cmp_imm(2,minimum);size_t skip=near_cond(0x82);
    for(unsigned k=3;k<=6;k++)v94_combine(lanes,0xef,k,k);
    cmp_imm(2,chunk);size_t small=near_cond(0x82);
    size_t loop=n;
    v94_pair_load(v,lanes,ic,0,0);v94_pair_load(v,lanes,ic,8*lanes,1);
    add_imm(ic,chunk);small_imm(2,5,chunk);cmp_imm(2,chunk);
    size_t again=near_cond(0x83);patch_near(again,loop);patch_near(small,n);
    cmp_imm(2,lanes);size_t no_tail=near_cond(0x82);
    v94_pair_load(v,lanes,ic,0,0);add_imm(ic,lanes);small_imm(2,5,lanes);
    patch_near(no_tail,n);
    for(unsigned k=0;k<2;k++){
        unsigned acc=3+2*k,op=ops[k];
        v94_combine(lanes,op,acc,acc+1);
        if(lanes==8){
            evex(3,1,0,0);emit(0x3b);emit(0xc0|(acc<<3)|2);emit(1);
            ymm_rr(op,acc,acc,2);
        }
        if(lanes>=4){
            vex(3,1,0,0);emit(0x39);emit(0xc0|(acc<<3)|k);emit(1);
        }
    }
    /* Do not clear the second accumulator's upper lanes before extracting
     * it. Both extractions must precede the single VZEROUPPER. */
    if(lanes>=4)OP(0xc5,0xf8,0x77);
    for(unsigned k=0;k<2;k++){
        unsigned acc=3+2*k,op=ops[k];
        if(lanes>=4)xmm_rr(op,acc,k);
        xmm_copy(0,acc);OP(0x66,0x0f,0x73,0xd8,0x08);xmm_rr(op,acc,0);
        gpr_from_xmm(0,acc);rr(v->op[k]==ADD?0x01:0x31,locals[v->total[k]],0);
    }
    patch_near(skip,n);if(feature)patch_near(feature,n);
}
static size_t v94_fused_loop(size_t start){
    if(!fuse_v94||!optimize||!vectorize||!direct_regs||virtual_main||!narr||start<prefix)return 0;
    V94Loop v,w;
    if(!v94_match(start,&v))return 0;
    unsigned adjacent=0;size_t first_end=v.end,second=0;
    if(v.count==1){
        /* Both loops start at literal zero. A predecessor cannot bypass
         * the first reset; only its own backedge can target its header. */
        if(start<2||ir[start-2].op!=ICON||ir[start-2].arg||
           ir[start-1].op!=STORE||ir[start-1].arg!=v.idx)return 0;
        size_t p=v.end;
        if(!match_ir(&p,ni,ICON,0)||!match_ir(&p,ni,STORE,v.idx))return 0;
        second=p;
        if(!v94_match(second,&w)||w.count!=1||w.idx!=v.idx||
           w.bound.op!=v.bound.op||w.bound.arg!=v.bound.arg)return 0;
        v.total[1]=w.total[0];v.array[1]=w.array[0];v.op[1]=w.op[0];v.end=w.end;v.count=2;adjacent=1;
    }
    if(v.idx==v.total[0]||v.idx==v.total[1]||v.total[0]==v.total[1]||
       local_types[v.idx]!=U64||local_types[v.total[0]]!=U64||local_types[v.total[1]]!=U64||
       v.array[0]>=narr||v.array[1]>=narr)return 0;
    if(v.bound.op==LOAD&&(v.bound.arg==v.idx||v.bound.arg==v.total[0]||v.bound.arg==v.total[1]||local_types[v.bound.arg]!=U64))return 0;
    unsigned len=(unsigned)arrays[v.array[0]].length;
    if(arrays[v.array[1]].length<len)len=(unsigned)arrays[v.array[1]].length;
    if(v.bound.op==ICON&&v.bound.arg>len)return 0;
    if(v99_fuse_auto&&(adjacent||v.array[0]!=v.array[1]||len<127||(v.bound.op==ICON&&v.bound.arg<127)))return 0;
    if(bench_kernel&&((prefix>start&&prefix<v.end)||(timer_end>start&&timer_end<v.end)))return 0;
    for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP){
        size_t to=(size_t)ir[j].arg;
        if(adjacent){
            if(j==first_end-1&&to==start)continue;
            if(j==v.end-1&&to==second)continue;
            if(j==start+3&&to==first_end)continue;
            if(to>=start&&to<v.end)return 0;
        }else if(to>start&&to<v.end)return 0;
    }
    unsigned ic=locals[v.idx],nb=1;
    if(v.bound.op==LOAD)nb=locals[v.bound.arg];else constant(nb,v.bound.arg);
    rr(0x39,ic,nb);jump(0x83,v.end);
    if(v.bound.op==LOAD){
        cmp_imm(nb,len);size_t valid=near_cond(0x86);
        constant(0,60);constant(7,76);OP(0x0f,0x05);patch_near(valid,n);
    }
    mov(2,nb);rr(0x29,2,ic);
    if(avx2&&avx512)v94_group(&v,8,ic,len,v93_zmm_min);
    if(avx2)v94_group(&v,4,ic,len,v93_avx_min);
    v94_group(&v,2,ic,len,v93_sse_min);
    rr(0x85,2,2);jump(0x84,v.end);
    size_t tail=n;
    arraymem(0x8b,0,ic,v.array[0]);rr(v.op[0]==ADD?0x01:0x31,locals[v.total[0]],0);
    if(v.array[0]!=v.array[1])arraymem(0x8b,0,ic,v.array[1]);
    rr(v.op[1]==ADD?0x01:0x31,locals[v.total[1]],0);
    add_imm(ic,1);small_imm(2,5,1);size_t again=near_cond(0x85);patch_near(again,tail);
    if(v99_fuse_auto)v99_fusions++;
    if(fuse_v94_stats)fprintf(stderr,"V94_FUSE adjacent=%u same_array=%u length=%u loads_per_element=%u\n",
        adjacent,v.array[0]==v.array[1],len,v.array[0]==v.array[1]?1u:2u);
    return v.end-start;
}
static size_t dynamic_reduce_loop(size_t start){
    if(!optimize||!vectorize||!dynamic_reduce_simd||virtual_main||!narr||start<prefix)return 0;
    size_t p=start;uint64_t idx,end64,total,a;
    if(!read_ir(&p,ni,LOAD,&idx)||p>=ni)return 0;
    Ins bound=ir[p++];
    if(bound.op!=LOAD&&bound.op!=ICON)return 0;
    if(!match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||!read_ir(&p,end,LOAD,&total)||
       !match_ir(&p,end,LOAD,idx)||!read_ir(&p,end,ALOAD,&a)||p>=end)return 0;
    Ins op=ir[p++];
    if(op.arg!=U64||(op.op!=ADD&&op.op!=XOR)||!match_ir(&p,end,STORE,total)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(idx==total||local_types[idx]!=U64||local_types[total]!=U64)return 0;
    if(bound.op==LOAD&&(bound.arg==idx||bound.arg==total||local_types[bound.arg]!=U64))return 0;
    if(bound.op==ICON&&(bound.arg<(simd_v93?2u:8u)||bound.arg>arrays[a].length))return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],sum=locals[total],nb=1;
    if(bound.op==LOAD)nb=locals[bound.arg];else constant(nb,bound.arg);
    rr(0x39,ic,nb);jump(0x83,end);
    if(bound.op==LOAD){
        cmp_imm(nb,arrays[a].length);size_t valid=near_cond(0x86);
        constant(0,60);constant(7,76);OP(0x0f,0x05);patch_near(valid,n);
    }
    mov(2,nb);rr(0x29,2,ic);
    unsigned opcode=op.op==ADD?0xd4:0xef;
    if(simd_v93){
        if(avx2&&avx512)v93_reduce_group(ic,sum,a,8,opcode,v93_zmm_min);
        if(avx2)v93_reduce_group(ic,sum,a,4,opcode,v93_avx_min);
        v93_reduce_group(ic,sum,a,2,opcode,v93_sse_min);
        if(simd_v93_stats)fprintf(stderr,"V93_SIMD op=%s array=%zu sse2=%llu avx2=%llu avx512=%llu widths=%u dynamic=%u\n",
            op.op==ADD?"add":"xor",(size_t)arrays[a].length,(unsigned long long)v93_sse_min,
            (unsigned long long)v93_avx_min,(unsigned long long)v93_zmm_min,
            avx2?(avx512?3u:2u):1u,bound.op==LOAD?1u:0u);
    }else{
        if(avx2&&avx512&&arrays[a].length>=32)dynamic_reduce_group(ic,sum,a,8,opcode);
        if(avx2&&arrays[a].length>=16)dynamic_reduce_group(ic,sum,a,4,opcode);
        if(arrays[a].length>=8)dynamic_reduce_group(ic,sum,a,2,opcode);
    }
    rr(0x85,2,2);jump(0x84,end);
    size_t tail=n;
    arraymem(0x8b,0,ic,a);rr(op.op==ADD?0x01:0x31,sum,0);
    add_imm(ic,1);small_imm(2,5,1);size_t again=near_cond(0x85);patch_near(again,tail);
    return end-start;
}
/* Small-number finite-state reduction. The FIRST transition preserves
 * full u64 wrapping before modulo. Subsequent state is < m, hence a
 * deterministic map on at most ten states. After m transitions every
 * orbit is on a cycle; lcm of all cycle lengths is a common period.
 * Packed 4-bit map for each exponent 0..m+period-1. No writable tables,
 * dynamic memory, SIMD requirement, or per-source-iteration work.
 * Only exact side-effect-free loops with distinct u64 locals qualify. */
static unsigned state_step(uint64_t x,uint64_t k,unsigned m,enum Op op){
    uint64_t v=op==ADD?x+k:op==SUB?x-k:op==MUL?x*k:x^k;
    return (unsigned)(v%m);
}
static unsigned state_gcd(unsigned a,unsigned b){
    while(b){unsigned r=a%b;a=b;b=r;}return a;
}
static size_t small_state_loop(size_t start){
    if(!optimize||!small_state||!strength_reduce||!direct_regs||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,k,m;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||!read_ir(&p,end,LOAD,&t)||t==idx||t==lim||
       !read_ir(&p,end,ICON,&k)||k>10||p>=end)return 0;
    Ins op=ir[p++];
    if(!direct_binary(op)||!read_ir(&p,end,ICON,&m)||m<1||m>10||
       !match_ir(&p,end,MOD,U64)||!match_ir(&p,end,STORE,t)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned modulus=(unsigned)m,period=1,map[10];uint64_t table[40];
    for(unsigned j=0;j<modulus;j++){
        unsigned seen[10]={0},v=j,step=1;
        while(!seen[v]){seen[v]=step++;v=state_step(v,k,modulus,op.op);}
        unsigned cycle=step-seen[v];period=period/state_gcd(period,cycle)*cycle;
        map[j]=j;
    }
    unsigned rows=modulus+period;
    if(rows>sizeof(table)/sizeof(*table))return 0;
    for(unsigned row=0;row<rows;row++){
        uint64_t packed=0;
        for(unsigned j=0;j<modulus;j++){
            packed|=(uint64_t)map[j]<<(4*j);
            map[j]=state_step(map[j],k,modulus,op.op);
        }
        table[row]=packed;
    }
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t];
    rr(0x39,ic,nb);jump(0x83,end);
    if(m==1){constant(tr,0);mov(ic,nb);return end-start;}
    mov(6,nb);rr(0x29,6,ic);small_imm(6,5,1);mov(ic,nb);
    /* First step must not reduce the initial state before wrapping. */
    mov(0,tr);
    if(!strength_imm(0,op,k))fail("small-state immediate");
    remainder_constant(0,m);mov(tr,0);
    mov(0,6);cmp_imm(0,modulus);size_t small=near_cond(0x82);
    if(period==1)constant(0,modulus);
    else{
        small_imm(0,5,modulus);constant(1,period);OP(0x31,0xd2,0x48,0xf7,0xf1);
        mov(0,2);small_imm(0,0,modulus);
    }
    patch_near(small,n);
    OP(0x4c,0x8d,0x1d);size_t address=n;imm(0,4); /* lea r11,[rip+table] */
    OP(0x4d,0x8b,0x1c,0xc3); /* mov r11,[r11+rax*8] */
    mov(1,tr);OP(0x48,0xc1,0xe1,0x02,0x49,0xd3,0xeb); /* shift by 4*state */
    small_imm(11,4,15);mov(tr,11);
    jump(0,end);patch_near(address,n);
    for(unsigned j=0;j<rows;j++)imm(table[j],8);
    return end-start;
}
/* Opt-in runtime invariant unsigned remainder recurrence:
 * while i<n: t=((t XOR key)+i)%m; i++
 * m/key/n are invariant (may alias each other, never t/i).
 * Empty loop performs no division, m=0 on positive trip exits 75.
 * m=1 eliminates loop; powers of two use a mask; otherwise one
 * preheader DIV computes floor(2^64/m), valid since m>=2.
 * For every x, q=high64(x*floor(2^64/m)) is exact or one too low.
 * Thus x-q*m is in [0,2*m), fits u64 (q*m<=x), and one
 * unsigned conditional subtraction yields exact remainder.
 * Scratch rax/rdx/rsi only, no live expression or source-local GPR.
 * No memory access, calls, interior entries, or moved side effects. */
/* V74: guarded numerator-width reduction. 8/16-bit domains use
 * full 32-bit registers (not partial-register arithmetic); 32-bit
 * domain uses a 64-bit product. Preconditions: t,key,n,m <= 2^(w-1)-1
 * and i<n, m>=2. First XOR stays below 2^(w-1), addition stays below
 * 2^w. Later t<m preserves this invariant. Floor reciprocal at scale
 * 2^w gives q or q-1, and a single unsigned correction is exact.
 * All original u64 locals remain canonical zero-extended. */
static void range_rr32(unsigned op,unsigned dst,unsigned src_reg){
    unsigned p=0x40|((src_reg>>3)<<2)|(dst>>3);
    if(p!=0x40)emit(p);
    emit(op);emit(0xc0|((src_reg&7)<<3)|(dst&7));
}
static void range_mul32(unsigned dst,unsigned src_reg){
    unsigned p=0x40|((dst>>3)<<2)|(src_reg>>3);
    if(p!=0x40)emit(p);
    OP(0x0f,0xaf);emit(0xc0|((dst&7)<<3)|(src_reg&7));
}
static void range_cmov32(unsigned dst,unsigned src_reg){
    unsigned p=0x40|((dst>>3)<<2)|(src_reg>>3);
    if(p!=0x40)emit(p);
    OP(0x0f,0x43);emit(0xc0|((dst&7)<<3)|(src_reg&7));
}
static void range_remainder_body(unsigned width,unsigned ic,unsigned nb,unsigned tr,unsigned kr,unsigned mr,size_t end){
    constant(0,UINT64_C(1)<<width);constant(2,0);
    rex(0,mr);emit(0xf7);emit(0xf0|(mr&7)); /* one preheader div */
    mov(6,0);
    size_t loop=n;
    range_rr32(0x31,tr,kr);range_rr32(0x01,tr,ic);mov(0,tr);
    if(width==32){
        multiply_reg(0,6);OP(0x48,0xc1,0xe8,32);
    }else{
        range_mul32(0,6);OP(0xc1,0xe8);emit(width);
    }
    range_mul32(0,mr);range_rr32(0x29,tr,0);
    mov(0,tr);range_rr32(0x29,0,mr);range_cmov32(tr,0);
    small_imm(ic,0,1);rr(0x39,ic,nb);
    size_t again=near_cond(0x82);patch_near(again,loop);jump(0,end);
}
/* V124 restricted phase-block cycle. Initial full-width remainder
 * first; subsequent t<m<=10. If key+15+n fits u64, all subsequent
 * XOR+counter sums are nonwrapping. At a fixed counter phase mod m,
 * the recurrence is a function on m states. A repeated state gives
 * an exact positive period. The 80-byte private history is restored
 * before any exit/fallback; no local register is borrowed. */
static void v124_runtime_cycle(unsigned ic,unsigned nb,unsigned tr,unsigned kr,unsigned mr,size_t end){
    cmp_imm(mr,10);size_t wide=near_cond(0x87);
    mov(0,nb);rr(0x29,0,ic);cmp_imm(0,256);size_t short_run=near_cond(0x82);
    mov(0,kr);small_imm(0,0,15);size_t key_wrap=near_cond(0x82);
    rr(0x01,0,nb);size_t sum_wrap=near_cond(0x82);
    /* One exact first transition, irrespective of initial state. */
    mov(0,tr);rr(0x31,0,kr);rr(0x01,0,ic);
    OP(0x31,0xd2);rex(0,mr);emit(0xf7);emit(0xf0|(mr&7));
    mov(tr,2);small_imm(ic,0,1);
    constant(0,0);constant(2,1);rex(0,mr);emit(0xf7);emit(0xf0|(mr&7));mov(6,0);
    OP(0x48,0x83,0xec,80);rr(0x31,0,0);
    for(unsigned j=0;j<10;j++)stackmem(0x89,0,8*j);
    size_t boundary=n;
    /* RAX = history[state]; REX.X selects high source-local index.
     * Zero sentinel is safe: at least one trip already executed. */
    OP(0x48|((tr>>3)<<1),0x8b,0x04,0xc4|((tr&7)<<3));
    rr(0x85,0,0);size_t repeated=near_cond(0x85);
    OP(0x48|((ic>>3)<<2)|((tr>>3)<<1),0x89,0x04|((ic&7)<<3),0xc4|((tr&7)<<3));
    mov(1,mr);
    size_t body=n;
    rr(0x31,tr,kr);rr(0x01,tr,ic);mov(0,tr);
    OP(0x48,0xf7,0xe6);multiply_reg(2,mr);rr(0x29,tr,2);
    mov(0,tr);rr(0x29,0,mr);
    rex(tr,0);OP(0x0f,0x43);emit(0xc0|((tr&7)<<3));
    small_imm(ic,0,1);rr(0x39,ic,nb);size_t finished=near_cond(0x83);
    small_imm(1,5,1);size_t more=near_cond(0x85);patch_near(more,body);
    emit(0xe9);size_t next=n;imm(0,4);patch_near(next,boundary);
    patch_near(repeated,n);
    mov(11,ic);rr(0x29,11,0); /* period = current - prior */
    mov(0,nb);rr(0x29,0,ic);OP(0x31,0xd2,0x49,0xf7,0xf3);
    mov(ic,nb);rr(0x29,ic,2); /* skip whole cycles, retain remainder */
    patch_near(finished,n);
    OP(0x48,0x83,0xc4,80);rr(0x39,ic,nb);jump(0x83,end);
    patch_near(sum_wrap,n);patch_near(key_wrap,n);patch_near(short_run,n);patch_near(wide,n);
    v124_mod_cycle_sites++;
}
/* Same exact recurrence with a literal divisor. RDI is scratch at
 * an empty expression stack; no source local or pooled register uses
 * it. Use the common guarded cycle engine and a compile-time reciprocal
 * for the tail and all guard-rejected inputs. Only small nonpowers of
 * two qualify, leaving all other constant lowering byte-identical. */
static size_t v124_constant_cycle(size_t start){
    if(!v124_mod_cycle||!optimize||!strength_reduce||!direct_regs||
       start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,key,m;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||!read_ir(&p,end,LOAD,&t)||
       t==idx||t==lim||!read_ir(&p,end,LOAD,&key)||key==idx||key==t||
       !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,LOAD,idx)||
       !match_ir(&p,end,ADD,U64)||!read_ir(&p,end,ICON,&m)||
       m<3||m>10||(m&(m-1))==0||
       !match_ir(&p,end,MOD,U64)||!match_ir(&p,end,STORE,t)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64||
       local_types[key]!=U64)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t],kr=locals[key],mr=7;
    rr(0x39,ic,nb);jump(0x83,end);
    constant(mr,m);
    v124_runtime_cycle(ic,nb,tr,kr,mr,end);
    uint64_t reciprocal=UINT64_MAX/m+(UINT64_MAX%m==m-1);
    constant(6,reciprocal);
    size_t loop=n;
    rr(0x31,tr,kr);rr(0x01,tr,ic);mov(0,tr);
    OP(0x48,0xf7,0xe6);multiply_reg(2,mr);rr(0x29,tr,2);
    mov(0,tr);rr(0x29,0,mr);
    rex(tr,0);OP(0x0f,0x43);emit(0xc0|((tr&7)<<3));
    small_imm(ic,0,1);rr(0x39,ic,nb);
    size_t again=near_cond(0x82);patch_near(again,loop);
    return end-start;
}
static size_t runtime_remainder_loop(size_t start){
    if(!optimize||!runtime_rem||!strength_reduce||!direct_regs||
       !hoist_invariants||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,t,key,m;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||!read_ir(&p,end,LOAD,&t)||
       t==idx||t==lim||!read_ir(&p,end,LOAD,&key)||key==idx||key==t||
       !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,LOAD,idx)||
       !match_ir(&p,end,ADD,U64)||!read_ir(&p,end,LOAD,&m)||
       m==idx||m==t||!match_ir(&p,end,MOD,U64)||!match_ir(&p,end,STORE,t)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    if(local_types[idx]!=U64||local_types[lim]!=U64||local_types[t]!=U64||
       local_types[key]!=U64||local_types[m]!=U64)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    unsigned ic=locals[idx],nb=locals[lim],tr=locals[t],kr=locals[key],mr=locals[m];
    rr(0x39,ic,nb);jump(0x83,end);
    rr(0x85,mr,mr);size_t nonzero=near_cond(0x85);mod_zero();patch_near(nonzero,n);
    cmp_imm(mr,1);size_t notone=near_cond(0x85);
    constant(tr,0);mov(ic,nb);jump(0,end);patch_near(notone,n);
    mov(6,mr);small_imm(6,5,1);
    rr(0x85,6,mr);size_t generic=near_cond(0x85);
    size_t maskloop=n;
    rr(0x31,tr,kr);rr(0x01,tr,ic);rr(0x21,tr,6);
    small_imm(ic,0,1);rr(0x39,ic,nb);
    size_t again=near_cond(0x82);patch_near(again,maskloop);jump(0,end);
    patch_near(generic,n);
    if(v124_mod_cycle)v124_runtime_cycle(ic,nb,tr,kr,mr,end);
    if(range_rem){
        /* One conservative range guard per candidate. Each failed guard
         * leaves the original locals untouched, including the counter. */
        mov(11,tr);rr(0x09,11,kr);rr(0x09,11,nb);rr(0x09,11,mr);
        for(unsigned width=8;width<=32;width*=2){
            cmp_imm(11,(UINT64_C(1)<<(width-1))-1);
            size_t wider=near_cond(0x87);
            range_remainder_body(width,ic,nb,tr,kr,mr,end);
            patch_near(wider,n);
        }
    }
    constant(0,0);constant(2,1);rex(0,mr);emit(0xf7);emit(0xf0|(mr&7)); /* div m */
    mov(6,0); /* one reciprocal per positive-trip loop */
    size_t loop=n;
    rr(0x31,tr,kr);rr(0x01,tr,ic);mov(0,tr);
    OP(0x48,0xf7,0xe6); /* mul rsi: rdx:rax */
    multiply_reg(2,mr);rr(0x29,tr,2);
    mov(0,tr);rr(0x29,0,mr);
    rex(tr,0);OP(0x0f,0x43);emit(0xc0|((tr&7)<<3)); /* cmovae tr,rax */
    small_imm(ic,0,1);rr(0x39,ic,nb);
    again=near_cond(0x82);patch_near(again,loop);
    return end-start;
}
/* V75: bounded symbolic affine fusion in Z/(2^64).
 * Each stack value is a vector of source-local coefficients plus a
 * constant. Only pure LOAD/ICON and u64 ADD/SUB/MUL are admitted;
 * multiplication requires at least one constant affine operand.
 * Finish only a whole statement RHS with at most one live variable.
 * Source reads are local and total; cancellation cannot erase effects.
 * No IR rewriting: earlier loop passes see the original instructions.
 * Explicitly preserve incoming targets, timer boundary and dead stores.
 * Cost gate counts primitive arithmetic/load-constant work, not CPU time.
 */
enum { FUSION_LIMIT=96 };
typedef struct {uint64_t coeff[VMAX],bias;unsigned mask;} Fusion;
static void plan_fusion(void){
    if(!affine_fusion||!optimize)return;
    memset(legacy.fusion_entry,0,legacy.count*sizeof(*legacy.fusion_entry));
    for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP)legacy.fusion_entry[ir[j].arg]=1;
}
static int fusion_binary(Fusion *a,const Fusion *b,enum Op op){
    if(op==MUL&&a->mask&&b->mask)return 0;
    uint64_t bias=a->bias;unsigned mask=0;
    for(size_t j=0;j<nv;j++){
        uint64_t v;
        if(op==MUL)v=a->coeff[j]*b->bias+b->coeff[j]*bias;
        else if(op==ADD)v=a->coeff[j]+b->coeff[j];
        else v=a->coeff[j]-b->coeff[j];
        a->coeff[j]=v;if(v)mask|=1u<<j;
    }
    a->bias=op==MUL?bias*b->bias:op==ADD?bias+b->bias:bias-b->bias;
    a->mask=mask;return 1;
}
static size_t affine_fusion_expr(size_t start){
    if(!optimize||!affine_fusion||!strength_reduce||!direct_regs||start<prefix)return 0;
    Fusion st[FUSION_LIMIT];size_t d=0,p=start,ops=0;
    for(;p<ni&&p-start<FUSION_LIMIT;p++){
        if(p!=start&&(legacy.fusion_entry[p]||(bench_kernel&&p==timer_end)))return 0;
        Ins x=ir[p];
        if(x.op==STORE||x.op==WRITE)break;
        if(x.op==ICON){st[d]=(Fusion){{0},x.arg,0};d++;continue;}
        if(x.op==LOAD&&local_types[x.arg]==U64){
            st[d]=(Fusion){{0},0,1u<<x.arg};st[d++].coeff[x.arg]=1;continue;
        }
        if(x.arg!=U64||(x.op!=ADD&&x.op!=SUB&&x.op!=MUL)||d<2)return 0;
        if(!fusion_binary(&st[d-2],&st[d-1],x.op))return 0;
        d--;ops++;
    }
    if(p>=ni||p-start==FUSION_LIMIT||d!=1||!ops||
       (ir[p].op!=STORE&&ir[p].op!=WRITE)||legacy.const_span[start]>=p-start)return 0;
    Fusion *v=&st[0];unsigned mask=v->mask;
    if(mask&&(mask&(mask-1)))return 0;
    size_t j=0;uint64_t a=0,b=v->bias;
    if(mask){while(!(mask&(1u<<j)))j++;a=v->coeff[j];}
    unsigned cost=(a&&a!=1?(short_imm(a)||!(a&(a-1))?1:2):0)+(a&&b?(short_imm(b)?1:2):0);
    if(ops<=cost)return 0;
    if(!a)constant(0,b);
    else{
        mov(0,locals[j]);
        if(a!=1&&!strength_imm(0,(Ins){MUL,U64,0},a)){constant(1,a);multiply_reg(0,1);}
        if(b&&!strength_imm(0,(Ins){ADD,U64,0},b)){constant(1,b);rr(0x01,0,1);}
    }
    return p-start;
}
/* V81: symbolic affine recurrence, wrapping unsigned u64.
 * Verify complete loop, one state assignment and exact unit increment.
 * Other pure local reads may cancel, but no surviving coefficient except
 * the state is admitted. No reads of memory, traps, I/O, calls or jumps
 * in the RHS. Empty iteration preserves every local. Positive iteration
 * sets counter to bound, including bound UINT64_MAX without wrapping.
 * Exponentiation of f(x)=a*x+b uses f(f(x))=a*a*x+(a+1)*b.
 * At most 64 squarings, independent of trip count. */
static size_t symbolic_affine_power(size_t start){
    if(!optimize||!affine_power||!strength_reduce||!direct_regs||
       !hoist_invariants||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||idx==lim||local_types[idx]!=U64||local_types[lim]!=U64)return 0;
    if(bench_kernel&&timer_end>start&&timer_end<end)return 0;
    Fusion st[FUSION_LIMIT];size_t d=0,first=p;
    for(;p<end&&p-first<FUSION_LIMIT;p++){
        Ins x=ir[p];
        if(x.op==STORE)break;
        if(x.op==ICON){st[d++]=(Fusion){{0},x.arg,0};continue;}
        if(x.op==LOAD&&local_types[x.arg]==U64){
            st[d]=(Fusion){{0},0,1u<<x.arg};st[d++].coeff[x.arg]=1;continue;
        }
        if(x.arg!=U64||(x.op!=ADD&&x.op!=SUB&&x.op!=MUL)||d<2)return 0;
        if(!fusion_binary(&st[d-2],&st[d-1],x.op))return 0;
        d--;
    }
    if(p>=end||p-first==FUSION_LIMIT||d!=1||ir[p].op!=STORE)return 0;
    uint64_t state=ir[p++].arg;
    if(state==idx||state==lim||local_types[state]!=U64||
       (st[0].mask&~(1u<<state))||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    for(size_t j=0;j<ni;j++)
        if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    uint64_t a=st[0].coeff[state],b=st[0].bias;
    unsigned ic=locals[idx],nb=locals[lim],x=locals[state];
    rr(0x39,ic,nb);jump(0x83,end);
    if(!a){constant(x,b);mov(ic,nb);return end-start;}
    mov(2,nb);rr(0x29,2,ic);
    if(a==1){
        if(b){constant(0,b);multiply_reg(2,0);rr(0x01,x,2);}
        mov(ic,nb);return end-start;
    }
    /* Even multiplier: after ceil(64/ctz(a)) iterations the initial
     * state disappears. f^k(0) is then a fixed point; clamp k safely.
     * Compute it at compile time and bypass all runtime squaring
     * when the trip count reaches that threshold. */
    if(!(a&1)){
        unsigned z=0;uint64_t v=a;while(!(v&1)){z++;v>>=1;}
        unsigned limit=(64+z-1)/z;
        uint64_t fixed=0;for(unsigned j=0;j<limit;j++)fixed=fixed*a+b;
        cmp_imm(2,limit);size_t short_trip=near_cond(0x82);
        constant(x,fixed);mov(ic,nb);jump(0,end);patch_near(short_trip,n);
    }
    constant(0,a);constant(1,b);
    size_t loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4);
    size_t skip=near_cond(0x84);
    multiply_reg(x,0);rr(0x01,x,1);patch_near(skip,n);
    OP(0x48,0xd1,0xea);
    size_t done=near_cond(0x84);
    mov(11,1);multiply_reg(1,0);rr(0x01,1,11);multiply_reg(0,0);
    OP(0xe9);size_t back=n;imm(0,4);patch_near(back,loop);
    patch_near(done,n);mov(ic,nb);
    return end-start;
}
/* V84: bounded whole-block polynomial synthesis in Z/(2^64).
 * One final observable local; all intermediate scalar stores are
 * symbolic substitutions. Accept only simple declarations and a
 * straight-line total u64 body. Reject nonlinear degree>2, effects,
 * branches, calls, memory, and nontrivial XOR. Fixed-size coefficient
 * table, no expression explosion. Equal cross/linear coefficients
 * permit a common-hub product of two affine factors. */
enum { POLY_LINEAR=1+VMAX, POLY_N=1+VMAX+VMAX*VMAX };
typedef struct {uint64_t c[POLY_N];} Polynomial;
static size_t poly_index(size_t a,size_t b){if(a>b){size_t t=a;a=b;b=t;}return POLY_LINEAR+a*VMAX+b;}
static unsigned poly_degree(const Polynomial *a){
    for(size_t j=POLY_LINEAR;j<POLY_N;j++)if(a->c[j])return 2;
    for(size_t j=1;j<POLY_LINEAR;j++)if(a->c[j])return 1;
    return 0;
}
static int poly_binary(Polynomial *a,const Polynomial *b,enum Op op){
    if(op==ADD||op==SUB){
        for(size_t j=0;j<POLY_N;j++)a->c[j]=op==ADD?a->c[j]+b->c[j]:a->c[j]-b->c[j];
        return 1;
    }
    unsigned da=poly_degree(a),db=poly_degree(b);
    if(op==XOR){
        if(!memcmp(a,b,sizeof(*a))){memset(a,0,sizeof(*a));return 1;}
        if(!da&&!db){a->c[0]^=b->c[0];return 1;}
        if(!db&&!b->c[0])return 1;
        if(!da&&!a->c[0]){*a=*b;return 1;}
        return 0;
    }
    if(op!=MUL||da+db>2)return 0;
    if(!db){for(size_t j=0;j<POLY_N;j++)a->c[j]*=b->c[0];return 1;}
    if(!da){uint64_t k=a->c[0];for(size_t j=0;j<POLY_N;j++)a->c[j]=k*b->c[j];return 1;}
    Polynomial z={{0}};
    z.c[0]=a->c[0]*b->c[0];
    for(size_t i=0;i<nv;i++){
        z.c[i+1]=a->c[i+1]*b->c[0]+b->c[i+1]*a->c[0];
        for(size_t j=0;j<nv;j++)z.c[poly_index(i,j)]+=a->c[i+1]*b->c[j+1];
    }
    *a=z;return 1;
}
static void poly_scale(unsigned reg,uint64_t k){
    if(!strength_imm(reg,(Ins){MUL,U64,0},k)){constant(11,k);multiply_reg(reg,11);}
}
static void poly_add_constant(unsigned reg,uint64_t k){
    if(!strength_imm(reg,(Ins){ADD,U64,0},k)){constant(11,k);rr(0x01,reg,11);}
}
static int poly_probe;
static size_t polynomial_block(size_t start){
    if(!poly_block||!optimize||!strength_reduce||!direct_regs||!common_expr||
       narr||nfunc||start!=prefix||ni<4||ni-4<=start||ni-start>4096)return 0;
    size_t end=ni-4;
    if(ir[end].op!=LOAD||ir[end+1].op!=WRITE||
       ir[end+2].op!=ICON||ir[end+3].op!=EXIT)return 0;
    if(bench_kernel&&timer_end!=end)return 0;
    Polynomial env[VMAX]={0},st[SMAX];unsigned seen=0;
    for(size_t j=0;j<nv;j++)if(local_types[j]!=U64)return 0;
    /* Restrict declarations to direct input or literal. Their effects
     * still execute normally before the symbolic block. */
    for(size_t j=0;j<start;){
        if(j+1>=start||ir[j+1].op!=STORE||
           (ir[j].op!=READ&&ir[j].op!=ICON))return 0;
        size_t k=ir[j+1].arg;
        if(seen&(1u<<k))return 0;
        seen|=1u<<k;
        if(ir[j].op==READ)env[k].c[k+1]=1;
        else env[k].c[0]=ir[j].arg;
        j+=2;
    }
    if(seen!=((1u<<nv)-1))return 0;
    size_t d=0,ops=0;
    for(size_t j=start;j<end;j++){
        Ins x=ir[j];
        if(x.op==ICON){if(d>=SMAX)return 0;st[d]=(Polynomial){{0}};st[d++].c[0]=x.arg;}
        else if(x.op==LOAD){if(d>=SMAX)return 0;st[d++]=env[x.arg];}
        else if(x.op==STORE){if(d!=1)return 0;env[x.arg]=st[--d];}
        else{
            if(d<2||x.arg!=U64||!poly_binary(&st[d-2],&st[d-1],x.op))return 0;
            d--;ops++;
        }
    }
    if(d||ops<8)return 0;
    Polynomial *a=&env[ir[end].arg];
    unsigned terms=0,work=0;
    for(size_t j=1;j<POLY_N;j++)if(a->c[j]){
        terms++;work+=j>=POLY_LINEAR?3:2;if(a->c[j]!=1)work+=2;
    }
    /* Common-hub factorization: c + (p*x+q)*sum(y_i).
     * Check every coefficient, not merely a few sampled inputs. */
    int hub=-1;unsigned group=0;uint64_t p=0,q=0;
    for(size_t i=0;i<nv&&hub<0;i++){
        unsigned mask=0;uint64_t pp=0,qq=0;int ok=!a->c[i+1];
        for(size_t j=0;j<nv;j++)if(j!=i&&a->c[poly_index(i,j)]){
            uint64_t k=a->c[poly_index(i,j)];
            if(!mask){pp=k;qq=a->c[j+1];}
            else if(k!=pp||a->c[j+1]!=qq)ok=0;
            mask|=1u<<j;
        }
        if(!mask||(mask&(mask-1))==0||a->c[poly_index(i,i)])continue;
        for(size_t j=0;j<nv;j++){
            if(j!=i&&!(mask&(1u<<j))&&a->c[j+1])ok=0;
            for(size_t k=j;k<nv;k++)if(j!=i&&k!=i&&a->c[poly_index(j,k)])ok=0;
        }
        if(ok){hub=(int)i;group=mask;p=pp;q=qq;}
    }
    if(hub>=0){
        unsigned count=0;for(size_t j=0;j<nv;j++)if(group&(1u<<j))count++;
        work=count+7;
    }
    if(ops<=work+2)return 0;
    if(poly_probe)return end-start;
    if(hub>=0){
        mov(0,locals[hub]);poly_scale(0,p);poly_add_constant(0,q);
        int first=1;
        for(size_t j=0;j<nv;j++)if(group&(1u<<j)){
            if(first){mov(1,locals[j]);first=0;}else rr(0x01,1,locals[j]);
        }
        multiply_reg(0,1);poly_add_constant(0,a->c[0]);
        mov(locals[ir[end].arg],0);
    }else{
        constant(2,a->c[0]);
        for(size_t j=0;j<nv;j++){
            if(a->c[j+1]){
                mov(0,locals[j]);poly_scale(0,a->c[j+1]);rr(0x01,2,0);
            }
            for(size_t k=j;k<nv;k++)if(a->c[poly_index(j,k)]){
                mov(0,locals[j]);multiply_reg(0,locals[k]);poly_scale(0,a->c[poly_index(j,k)]);rr(0x01,2,0);
            }
        }
        mov(locals[ir[end].arg],2);
    }
    if(poly_stats)fprintf(stderr,"POLY_BLOCK ops=%zu terms=%u cost=%u factored=%d\n",ops,terms,work,hub>=0);
    return end-start;
}
/* V85: exact affine state transition over Z/(2^64).
 * At most four changing locals plus homogeneous constant. Symbolically
 * execute sequential assignments, verify complete loop and unit counter,
 * reject external surviving coefficients and all effects/traps.
 * Precompute 64 matrix powers in the compiler. Generated code only
 * applies selected powers; no runtime matrix multiplication.
 * If (M-I)^3=0, use I+nN+choose(n,2)N^2, with division before
 * multiplication, so the binomial is correct even at UINT64_MAX.
 * One matched loop per main bounds emitted code growth.
 */
enum { MATRIX_DIM=5, MATRIX_LIMIT=256 };
typedef struct {uint64_t a[MATRIX_DIM][MATRIX_DIM];} JumpMatrix;
static int matrix_emitted,recurrence_v101,recurrence_v101_stats,phase_v102,phase_v102_stats;
static unsigned v102_phases,v102_bytes;
static int chain_v103,chain_v103_stats;
static unsigned v103_groups,v103_fused;
static int power_v104,power_v104_stats;
static unsigned v104_tables,v104_table_bytes,v104_zero_bias;
static int compress_v105,compress_v105_stats;
static unsigned v105_tables,v105_bytes,v105_old_bytes,v105_even,v105_fallback;
static int adaptive_v106,adaptive_v106_stats,startup_v107,startup_v107_stats;
static unsigned v106_direct,v106_scalar,v106_table,v106_bytes,v106_rejected;
static unsigned v101_loops,v101_runtime,v101_closed,v101_bytes;
static JumpMatrix matrix_product(JumpMatrix a,JumpMatrix b,unsigned dim){
    JumpMatrix z={0};
    for(unsigned i=0;i<dim;i++)for(unsigned j=0;j<dim;j++)
        for(unsigned k=0;k<dim;k++)z.a[i][j]+=a.a[i][k]*b.a[k][j];
    return z;
}
static JumpMatrix matrix_identity(unsigned dim){
    JumpMatrix z={0};for(unsigned i=0;i<dim;i++)z.a[i][i]=1;return z;
}
static int matrix_zero(const JumpMatrix *a){
    for(unsigned i=0;i<MATRIX_DIM;i++)for(unsigned j=0;j<MATRIX_DIM;j++)if(a->a[i][j])return 0;
    return 1;
}
static void matrix_dot(const uint64_t *row,const unsigned *regs,unsigned k){
    constant(0,row[k]);
    for(unsigned j=0;j<k;j++)if(row[j]){
        mov(1,regs[j]);poly_scale(1,row[j]);rr(0x01,0,1);
    }
}
static void matrix_apply(const JumpMatrix *a,const unsigned *regs,unsigned k){
    unsigned changed=0;
    for(unsigned i=0;i<k;i++){
        int same=a->a[i][k]==0;
        for(unsigned j=0;j<k;j++)if(a->a[i][j]!=(uint64_t)(i==j))same=0;
        if(same)continue;
        matrix_dot(a->a[i],regs,k);stackmem(0x89,0,i*8);changed|=1u<<i;
    }
    for(unsigned i=0;i<k;i++)if(changed&(1u<<i))stackmem(0x8b,regs[i],i*8);
}
static void matrix_closed(const JumpMatrix *n1,const JumpMatrix *n2,const unsigned *regs,unsigned k,int degree){
    /* rdx contains the exact trip count; stack slots 0..24 are
     * simultaneous output snapshots. 40/48 hold temporary binomial/term.
     * At statement entry the expression stack is empty. */
    if(degree==2){
        mov(0,2);OP(0x48,0xd1,0xe8); /* floor(n/2) */
        mov(1,2);small_imm(1,5,1);
        OP(0x48,0xf7,0xc2);imm(1,4);
        OP(0x48,0x0f,0x45,0xca); /* cmovne rcx,rdx */
        multiply_reg(0,1);stackmem(0x89,0,40);
    }
    for(unsigned i=0;i<k;i++){
        if(degree==2){
            matrix_dot(n2->a[i],regs,k);stackmem(0x8b,11,40);multiply_reg(0,11);
            stackmem(0x89,0,48);
        }
        matrix_dot(n1->a[i],regs,k);multiply_reg(0,2);rr(0x01,0,regs[i]);
        if(degree==2){stackmem(0x8b,11,48);rr(0x01,0,11);}
        stackmem(0x89,0,i*8);
    }
    for(unsigned i=0;i<k;i++)stackmem(0x8b,regs[i],i*8);
}
static int matrix_budget,matrix_compact,auto_v89,auto_v89_stats;
/* Exact Fibonacci subspace: a'=a+b, b'=a. Extra written rows may
 * be identities or aliases of the NEW b; preserve every live output.
 * All arithmetic is modulo 2^64. For M^t=[[p+q,p],[p,q]],
 * squaring gives p'=p*(p+2q), q'=p*p+q*q. No division or overflow trap. */
static int fib_shape(const JumpMatrix *m,unsigned k,unsigned *a,unsigned *b,unsigned *aliases){
    for(unsigned i=0;i<k;i++)for(unsigned j=0;j<k;j++)if(i!=j){
        int ok=!m->a[i][k]&&!m->a[j][k];
        for(unsigned x=0;x<k;x++)if(m->a[i][x]!=(uint64_t)(x==i||x==j)||m->a[j][x]!=(uint64_t)(x==i))ok=0;
        if(!ok)continue;
        unsigned mask=0;
        for(unsigned z=0;z<k;z++)if(z!=i&&z!=j){
            int identity=!m->a[z][k],alias=identity;
            for(unsigned x=0;x<k;x++){
                if(m->a[z][x]!=(uint64_t)(x==z))identity=0;
                if(m->a[z][x]!=(uint64_t)(x==i))alias=0;
            }
            if(alias)mask|=1u<<z;
            else if(!identity)ok=0;
        }
        if(ok){*a=i;*b=j;*aliases=mask;return 1;}
    }
    return 0;
}
static size_t v89_skip(void){emit(0xe9);size_t at=n;imm(0,4);return at;}
static void fib_emit(unsigned a,unsigned b){
    /* rdx=nonzero trip count. rsi=p, rdi=q. rax,rcx,r11 temps.
     * Neither local nor pooled/hoisted registers alias these. */
    small_imm(2,7,8);size_t big=near_cond(0x87);
    size_t loop=n;
    mov(0,a);rr(0x01,a,b);mov(b,0);
    small_imm(2,5,1);size_t again=near_cond(0x85);patch_near(again,loop);
    size_t direct_done=v89_skip();patch_near(big,n);
    constant(6,1);constant(7,0);
    loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4); /* test rdx,1 */
    size_t skip=near_cond(0x84);
    mov(0,6);rr(0x01,0,7);multiply_reg(0,a);
    mov(1,6);multiply_reg(1,b);rr(0x01,0,1);
    mov(1,6);multiply_reg(1,a);
    mov(11,7);multiply_reg(11,b);rr(0x01,1,11);
    mov(a,0);mov(b,1);
    patch_near(skip,n);
    OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
    mov(0,7);rr(0x01,0,7);rr(0x01,0,6);multiply_reg(0,6);
    mov(1,6);multiply_reg(1,6);
    mov(11,7);multiply_reg(11,7);rr(0x01,1,11);
    mov(6,0);mov(7,1);
    size_t back=v89_skip();patch_near(back,loop);
    patch_near(done,n);patch_near(direct_done,n);
}
/* V101 compact general two-state affine recurrence.
 * RDX holds remaining trips. Coefficients are six qwords in the
 * otherwise dead expression stack, 0..47; simultaneous square in
 * 64..111. RAX/RCX/R11 scratch, RSI first output. No local/pool
 * registers clobbered except the two explicitly changed states.
 * Runtime squaring uses the exact 2x2 identity (A^2 off-diagonal
 * entries = off-diagonal * trace), plus b' = A*b+b. */
static void v101_product(unsigned dst,unsigned tmp,unsigned a,unsigned b){
    stackmem(0x8b,dst,a*8);stackmem(0x8b,tmp,b*8);multiply_reg(dst,tmp);
}
static void v101_dynamic_dot(unsigned row,unsigned a,unsigned b){
    stackmem(0x8b,0,(row*2)*8);multiply_reg(0,a);
    stackmem(0x8b,1,(row*2+1)*8);multiply_reg(1,b);rr(0x01,0,1);
    stackmem(0x8b,1,(4+row)*8);rr(0x01,0,1);
}
static void v101_square(void){
    /* cross = m01*m10; trace = m00+m11. */
    v101_product(0,1,1,2);mov(6,0);
    stackmem(0x8b,0,0);stackmem(0x8b,1,24);rr(0x01,0,1);mov(7,0);
    v101_product(0,1,0,0);rr(0x01,0,6);stackmem(0x89,0,64);
    stackmem(0x8b,0,8);multiply_reg(0,7);stackmem(0x89,0,72);
    stackmem(0x8b,0,16);multiply_reg(0,7);stackmem(0x89,0,80);
    v101_product(0,1,3,3);rr(0x01,0,6);stackmem(0x89,0,88);
    for(unsigned i=0;i<2;i++){
        v101_product(0,1,2*i,4);
        v101_product(6,1,2*i+1,5);rr(0x01,0,6);
        stackmem(0x8b,1,(4+i)*8);rr(0x01,0,1);stackmem(0x89,0,96+i*8);
    }
    for(unsigned i=0;i<6;i++){stackmem(0x8b,0,64+i*8);stackmem(0x89,0,i*8);}
}
/* R08: exact two-coefficient left-to-right exponentiation.
 * RDX positive exponent -> descending bit mask, stack[0] original
 * exponent; RSI=u, RDI=v, RAX/RCX/R11 temporaries. No optional ISA.
 * Only the two proven matrix shapes use this path. */
static void v125_scale(unsigned r,unsigned k){
    rex(r,r);OP(0x6b);emit(0xc0|((r&7)<<3)|(r&7));emit(k);
}
static int v125_coupled(const JumpMatrix *m,unsigned k){
    return k==2&&m->a[0][0]==3&&m->a[0][1]==1&&m->a[0][2]==7&&
                 m->a[1][0]==3&&m->a[1][1]==6&&m->a[1][2]==7;
}
static void v125_emit(const JumpMatrix *m,unsigned a,unsigned b,int fib){
    cmp_imm(2,8);size_t big=near_cond(0x87),loop=n;
    if(fib){mov(0,a);rr(0x01,a,b);mov(b,0);}
    else{unsigned regs[2]={a,b};matrix_apply(m,regs,2);}
    small_imm(2,5,1);size_t again=near_cond(0x85);patch_near(again,loop);
    size_t small_done=v89_skip();patch_near(big,n);
    stackmem(0x89,2,0);
    OP(0x48,0x0f,0xbd,0xca); /* bsr rcx,rdx */
    constant(2,1);OP(0x48,0xd3,0xe2,0x48,0xd1,0xea);
    constant(6,1);constant(7,0);
    loop=n;
    mov(0,6);multiply_reg(0,6); /* uu */
    mov(1,7);multiply_reg(1,7); /* vv */
    if(fib)rr(0x01,1,0);
    else{mov(11,0);v125_scale(11,15);rr(0x29,1,11);v125_scale(0,9);}
    multiply_reg(7,6);rr(0x01,7,7);rr(0x01,0,7);
    mov(6,0);mov(7,1);
    OP(0x48,0x85,0x14,0x24); /* test [rsp],rdx */
    size_t zero=near_cond(0x84);
    mov(0,6);if(!fib)v125_scale(6,9);
    rr(0x01,6,7);mov(7,0);
    if(!fib){v125_scale(7,15);OP(0x48,0xf7,0xdf);}
    patch_near(zero,n);
    OP(0x48,0xd1,0xea);again=near_cond(0x85);patch_near(again,loop);
    if(fib){
        mov(0,6);rr(0x01,0,7);multiply_reg(0,a);
        mov(11,6);multiply_reg(11,b);rr(0x01,0,11);
        mov(1,6);multiply_reg(1,a);
        mov(11,7);multiply_reg(11,b);rr(0x01,1,11);
    }else{
        /* Translate by exact fixed point (-4,1). Both output
         * expressions use original translated source registers. */
        small_imm(a,0,4);small_imm(b,5,1);
        mov(0,a);v125_scale(0,3);rr(0x01,0,b);multiply_reg(0,6);
        mov(11,a);multiply_reg(11,7);rr(0x01,0,11);small_imm(0,5,4);
        mov(1,a);v125_scale(1,3);mov(2,b);v125_scale(2,6);
        rr(0x01,1,2);multiply_reg(1,6);
        mov(2,b);multiply_reg(2,7);rr(0x01,1,2);small_imm(1,0,1);
    }
    mov(a,0);mov(b,1);patch_near(small_done,n);
}
static void v101_runtime2(const JumpMatrix *m,const unsigned *regs){
    /* Small trip path uses constant coefficients with existing native
     * strength reduction. No stack coefficient initialization there. */
    cmp_imm(2,8);size_t big=near_cond(0x87),loop=n;
    matrix_apply(m,regs,2);
    small_imm(2,5,1);size_t again=near_cond(0x85);patch_near(again,loop);
    size_t done_small=v89_skip();patch_near(big,n);
    for(unsigned i=0;i<2;i++)for(unsigned j=0;j<2;j++){
        constant(0,m->a[i][j]);stackmem(0x89,0,(i*2+j)*8);
    }
    for(unsigned i=0;i<2;i++){constant(0,m->a[i][2]);stackmem(0x89,0,(4+i)*8);}
    loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4);size_t skip=near_cond(0x84);
    v101_dynamic_dot(0,regs[0],regs[1]);mov(6,0);
    v101_dynamic_dot(1,regs[0],regs[1]);mov(regs[1],0);mov(regs[0],6);
    patch_near(skip,n);
    OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
    v101_square();
    size_t back=v89_skip();patch_near(back,loop);
    patch_near(done,n);patch_near(done_small,n);
}
/* V102 one-step phase stabilization. A pure affine diamond updates
 * one u64 value; the condition variable is set to a literal on every
 * iteration, then the counter increments. Once the first iteration
 * executes, the same arm is selected for all remaining iterations.
 * No speculative arithmetic that can trap; no external interior entry.
 * The two arms may depend on the previous flag, counter, or invariant
 * inputs; for the repeated arm substitute the stabilized flag and
 * reject counter dependence. Use affine exponentiation with runtime
 * invariant bias and compile-time multiplier. */
static int v102_arm(size_t start,size_t end,unsigned *dst,Fusion *out){
    Fusion st[SMAX];unsigned d=0;
    if(start>=end||ir[end-1].op!=STORE)return 0;
    for(size_t p=start;p+1<end;p++){
        Ins x=ir[p];
        if(x.op==ICON){if(d==SMAX)return 0;st[d++]=(Fusion){{0},x.arg,0};}
        else if(x.op==LOAD&&local_types[x.arg]==U64){
            if(d==SMAX)return 0;
            st[d]=(Fusion){{0},0,1u<<x.arg};st[d++].coeff[x.arg]=1;
        }else{
            if(d<2||x.arg!=U64||(x.op!=ADD&&x.op!=SUB&&x.op!=MUL)||!fusion_binary(&st[d-2],&st[d-1],x.op))return 0;
            d--;
        }
    }
    if(d!=1||local_types[ir[end-1].arg]!=U64)return 0;
    *dst=(unsigned)ir[end-1].arg;*out=st[0];return 1;
}
static void v102_dot(const Fusion *f){
    constant(0,f->bias);
    for(unsigned k=0;k<nv;k++)if(f->coeff[k]){
        mov(1,locals[k]);poly_scale(1,f->coeff[k]);rr(0x01,0,1);
    }
}
/* V104 static affine powers: f^(2^j)(x)=A[j]*x+S[j]*b.
 * Coefficients generated in unsigned arithmetic, embedded inline
 * behind a direct branch. Iterate only the set bits of the runtime
 * exponent. Baseline x register cannot alias scratch registers.
 * No dynamic allocation or writable executable memory. */
static void v104_power(unsigned x,uint64_t scale,const Fusion *bias){
    unsigned has=bias->bias!=0;
    for(unsigned k=0;k<nv;k++)if(bias->coeff[k])has=1;
    if(has){v102_dot(bias);mov(6,0);}
    /* RDI=RIP-relative address of immutable coefficient table. */
    OP(0x48,0x8d,0x3d);size_t addr=n;imm(0,4);
    size_t loop=n;
    OP(0x48,0x0f,0xbc,0xca); /* bsf rcx,rdx, nonzero by caller */
    OP(0x48,0x8b,0x04,0xcf); /* mov rax,[rdi+rcx*8] */
    multiply_reg(x,0);
    if(has){
        OP(0x48,0x8b,0x84,0xcf);imm(512,4);
        multiply_reg(0,6);rr(0x01,x,0);
    }
    mov(11,2);small_imm(11,5,1);rr(0x21,2,11);
    size_t again=near_cond(0x85);patch_near(again,loop);
    size_t skip=v89_skip();patch_near(addr,n);
    uint64_t a[64],g[64];a[0]=scale;g[0]=1;
    for(unsigned k=1;k<64;k++){a[k]=a[k-1]*a[k-1];g[k]=g[k-1]*(a[k-1]+1);}
    for(unsigned k=0;k<64;k++)imm(a[k],8);
    if(has)for(unsigned k=0;k<64;k++)imm(g[k],8);
    patch_near(skip,n);
    v104_tables++;v104_table_bytes+=has?1024u:512u;v104_zero_bias+=!has;
}
/* V105: one coefficient per bit. For odd a with nonzero bias,
 * A=1+(a-1)S; update x += S*((a-1)x+b).
 * For even a, 1-a is odd and invertible; shift by the exact fixed
 * point h=b/(1-a), then multiply by a^e. At e>=ceil(64/v2(a))
 * the output is h. Drop identity/zero suffixes from the table.
 * No division, no BMI, unsigned arithmetic throughout. */
static uint64_t v105_inverse(uint64_t odd){
    uint64_t y=1;
    for(unsigned j=0;j<6;j++)y*=2-odd*y;
    if(odd*y!=1)fail("V105 inverse invariant");
    return y;
}
static int v105_power(unsigned x,uint64_t scale,const Fusion *bias){
    unsigned has=bias->bias!=0;
    for(unsigned k=0;k<nv;k++)if(bias->coeff[k])has=1;
    int even=!(scale&1),geometric=!even&&has;
    uint64_t a=scale,g=1,table[64];unsigned count=0;
    while(count<64){
        if((even&&!a)||(!even&&(geometric?!g:a==1)))break;
        table[count++]=geometric?g:a;g*=a+1;a*=a;
    }
    if(!count||v105_bytes+count*8u>4096u)return 0;
    size_t zero=0,saturated=0,normal=0;
    if(has){
        v102_dot(bias);
        if(even)poly_scale(0,v105_inverse(1-scale));
        mov(6,0);
    }
    if(even){
        unsigned cutoff=(64u+(unsigned)__builtin_ctzll(scale)-1u)/(unsigned)__builtin_ctzll(scale);
        cmp_imm(2,cutoff);saturated=near_cond(0x83);
        if(has)rr(0x29,x,6);
    }else if(count<64){
        constant(11,(UINT64_C(1)<<count)-1);rr(0x21,2,11);zero=near_cond(0x84);
    }
    if(geometric)constant(11,scale-1);
    OP(0x48,0x8d,0x3d);size_t addr=n;imm(0,4);
    size_t loop=n;
    OP(0x48,0x0f,0xbc,0xca);
    OP(0x48,0x8b,0x04,0xcf);
    if(geometric){
        mov(1,x);multiply_reg(1,11);rr(0x01,1,6);multiply_reg(0,1);rr(0x01,x,0);
    }else multiply_reg(x,0);
    mov(1,2);small_imm(1,5,1);rr(0x21,2,1);
    size_t again=near_cond(0x85);patch_near(again,loop);
    if(even){
        if(has)rr(0x01,x,6);
        normal=v89_skip();patch_near(saturated,n);
        if(has)mov(x,6);else constant(x,0);
        patch_near(normal,n);
    }
    size_t skip=v89_skip();patch_near(addr,n);
    for(unsigned j=0;j<count;j++)imm(table[j],8);
    patch_near(skip,n);if(zero)patch_near(zero,n);
    v105_tables++;v105_bytes+=count*8u;v105_old_bytes+=has?1024u:512u;v105_even+=even;
    return 1;
}
/* V106 size-aware portfolio. Exact direct special cases first:
 * f(x)=-x+b has order two; if c=a-1 and c*c=0, binomial
 * expansion terminates at degree two. General pure powers omit
 * the bias path. For other cases compare actual emitted byte
 * lengths of compact and compressed candidates. This is a static
 * size heuristic, not a measured per-CPU latency model. */
static void v106_compact(unsigned x,uint64_t scale,const Fusion *bias,unsigned has){
    if(has){v102_dot(bias);mov(1,0);}
    constant(0,scale);
    size_t loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4);
    size_t skip=near_cond(0x84);
    multiply_reg(x,0);if(has)rr(0x01,x,1);
    patch_near(skip,n);
    OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
    if(has){mov(11,1);multiply_reg(1,0);rr(0x01,1,11);}
    multiply_reg(0,0);
    size_t again=v89_skip();patch_near(again,loop);patch_near(done,n);
}
static void v106_power(unsigned x,uint64_t scale,const Fusion *bias){
    unsigned has=bias->bias!=0;
    for(unsigned k=0;k<nv;k++)if(bias->coeff[k])has=1;
    size_t first=n;
    uint64_t c=scale-1;
    if(scale==UINT64_MAX){
        OP(0x48,0xf7,0xc2);imm(1,4);size_t skip=near_cond(0x84);
        if(has){v102_dot(bias);rr(0x29,0,x);mov(x,0);}
        else {rex(0,x);emit(0xf7);emit(0xd8|(x&7));}
        patch_near(skip,n);
        v106_direct++;
    }else if(c*c==0){
        /* x' = x + e*(c*x+b) + C(e,2)*c*b. Compute the
         * binomial without truncating the product before division. */
        if(has){v102_dot(bias);mov(6,0);}
        constant(0,c);multiply_reg(0,x);
        if(has)rr(0x01,0,6);
        multiply_reg(0,2);rr(0x01,x,0);
        if(has){
            mov(0,2);OP(0x48,0xd1,0xe8);
            mov(1,2);small_imm(1,5,1);
            OP(0x48,0xf7,0xc2);imm(1,4);
            OP(0x48,0x0f,0x45,0xca);
            multiply_reg(0,1);multiply_reg(0,6);poly_scale(0,c);rr(0x01,x,0);
        }
        v106_direct++;
    }else{
        v106_compact(x,scale,bias,has);
        size_t baseline=n-first;
        /* A general odd multiplier needs almost a full table;
         * skip that search rather than spend compiler time on it.
         * Even multipliers are bounded to <=48 bytes of powers. */
        if(!(scale&1)){
            unsigned ct=v105_tables,cb=v105_bytes,ob=v105_old_bytes,ce=v105_even;
            n=first;
            int ok=v105_power(x,scale,bias);
            size_t candidate=n-first;
            if(ok&&candidate<=baseline+64u&&candidate+64u<=(has?1024u:512u)){
                v106_table++;
            }else{
                n=first;v105_tables=ct;v105_bytes=cb;v105_old_bytes=ob;v105_even=ce;
                v106_compact(x,scale,bias,has);v106_scalar++;v106_rejected++;
            }
        }else v106_scalar++;
    }
    v106_bytes+=(unsigned)(n-first);
}
static void v102_power(unsigned x,uint64_t scale,const Fusion *bias){
    /* RDX remaining nonzero count. First arm already applied. */
    if(!scale){v102_dot(bias);mov(x,0);return;}
    if(scale==1){
        v102_dot(bias);multiply_reg(0,2);rr(0x01,x,0);return;
    }
    if(power_v104&&adaptive_v106){v106_power(x,scale,bias);return;}
    if(power_v104){
        if(!compress_v105){v104_power(x,scale,bias);return;}
        if(v105_power(x,scale,bias))return;
        v105_fallback++;
    }
    v102_dot(bias);mov(1,0);constant(0,scale);
    size_t loop=n;
    OP(0x48,0xf7,0xc2);imm(1,4);
    size_t skip=near_cond(0x84);
    multiply_reg(x,0);rr(0x01,x,1);patch_near(skip,n);
    OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
    mov(11,1);multiply_reg(1,0);rr(0x01,1,11);multiply_reg(0,0);
    size_t again=v89_skip();patch_near(again,loop);patch_near(done,n);
}
static int v102_condition(enum Op op,uint64_t left,uint64_t right){
    return op==EQ?left==right:op==NE?left!=right:left<right;
}
/* V103 exact structural equivalence of adjacent reset/phase loops.
 * Every internal jump must have the identical relative destination.
 * No external entry into any consumed region; first reset dominates
 * the first header. The only mutable values are flag/state/counter,
 * so the stable arm and its invariant bias remain identical.
 * For odd a, f(x)=a*x+b satisfies f^(2^64)=identity mod 2^64:
 * induction by squaring yields a^(2^j)=1 mod 2^j and geometric
 * bias divisible by 2^j. For even a, f^64 is a constant fixed point.
 * Thus a potentially 69-bit combined exponent needs only its low
 * 64 bits for odd a, or saturation at 64 for even a. */
static int v103_same(size_t a,size_t b,size_t len){
    if(b+len>=ni)return 0;
    for(size_t k=0;k<len;k++){
        Ins x=ir[a+k],y=ir[b+k];
        if(x.op!=y.op)return 0;
        if(x.op==JMP||x.op==JZ){
            if(x.arg<a||x.arg>a+len||y.arg!=b+(x.arg-a))return 0;
        }else if(x.arg!=y.arg)return 0;
    }
    return 1;
}
static unsigned v103_chain(size_t start,size_t end,unsigned idx,size_t *final){
    *final=end;
    if(!chain_v103||start<prefix+2||ir[start-2].op!=ICON||ir[start-2].arg||
       ir[start-1].op!=STORE||ir[start-1].arg!=idx)return 1;
    /* A direct edge to the first header would bypass the zero reset. */
    for(size_t j=0;j<ni;j++)if((ir[j].op==JMP||ir[j].op==JZ)&&
        ir[j].arg==start&&j!=end-1)return 1;
    size_t len=end-start;unsigned count=1;
    while(count<32){
        size_t p=*final;
        if(p+2>=ni||ir[p].op!=ICON||ir[p].arg||ir[p+1].op!=STORE||ir[p+1].arg!=idx||
           !v103_same(start,p+2,len))break;
        size_t next=p+2+len;
        if(bench_kernel&&timer_end>start&&timer_end<next)break;
        int safe=1;
        for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP){
            size_t to=(size_t)ir[j].arg;
            if(to>=p&&to<next&&!(j>=p+2&&j<next)&&
               !(j==p-len+3&&to==p)){safe=0;break;}
        }
        if(!safe)break;
        *final=next;count++;
    }
    return count;
}
static void v103_exponent(unsigned bound,unsigned copies,uint64_t scale){
    if(scale&1){
        mov(2,bound);constant(11,copies);multiply_reg(2,11);small_imm(2,5,1);
        return;
    }
    unsigned cutoff=(65+copies-1)/copies;
    cmp_imm(bound,cutoff);size_t small=near_cond(0x82);
    constant(2,64);size_t done=v89_skip();patch_near(small,n);
    mov(2,bound);constant(11,copies);multiply_reg(2,11);small_imm(2,5,1);
    patch_near(done,n);
}
static size_t v102_phase_loop(size_t start){
    if(!phase_v102||!optimize||!direct_regs||!strength_reduce||!hoist_invariants||
       start<prefix||v102_phases>=32||v102_bytes>=8192)return 0;
    size_t p=start;uint64_t idx,lim,end64;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end>=ni||end<=p||end-p>MATRIX_LIMIT||idx==lim||
       local_types[idx]!=U64||local_types[lim]!=U64||p+4>=end)return 0;
    if(bench_kernel&&timer_end>start&&timer_end<end)return 0;
    size_t cond=p;Ins left=ir[p++],right=ir[p++],op=ir[p++];
    int reverse=left.op==ICON&&right.op==LOAD;
    if(!reverse&&(left.op!=LOAD||right.op!=ICON))return 0;
    if(op.op!=EQ&&op.op!=NE&&op.op!=LT)return 0;
    unsigned flag=(unsigned)(reverse?right.arg:left.arg);
    uint64_t key=reverse?left.arg:right.arg,else64;
    if(flag==idx||flag==lim||local_types[flag]!=U64||!read_ir(&p,end,JZ,&else64))return 0;
    size_t other=(size_t)else64;
    if(other<=p+1||other>=end||ir[other-1].op!=JMP)return 0;
    size_t join=(size_t)ir[other-1].arg;
    if(join<=other||join>=end)return 0;
    unsigned a,b;Fusion yes,no;
    if(!v102_arm(p,other-1,&a,&yes)||!v102_arm(other,join,&b,&no)||a!=b||
       a==idx||a==lim||a==flag)return 0;
    p=join;uint64_t stable;
    if(!read_ir(&p,end,ICON,&stable)||!match_ir(&p,end,STORE,flag)||
       !pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP){
        size_t to=(size_t)ir[j].arg;
        if(to>start&&to<end&&j!=cond+3&&j!=other-1)return 0;
    }
    int select=v102_condition(op.op,reverse?key:stable,reverse?stable:key);
    Fusion tail=select?yes:no;
    if(tail.coeff[idx])return 0;
    tail.bias+=tail.coeff[flag]*stable;tail.coeff[flag]=0;
    uint64_t scale=tail.coeff[a];tail.coeff[a]=0;
    size_t final=end;unsigned copies=v103_chain(start,end,(unsigned)idx,&final);
    size_t first=n,fix=nf;
    unsigned old_tables=v104_tables,old_table_bytes=v104_table_bytes,old_zero_bias=v104_zero_bias;
    unsigned old_ct=v105_tables,old_cb=v105_bytes,old_ob=v105_old_bytes,old_ce=v105_even,old_cf=v105_fallback;
    unsigned old_d=v106_direct,old_s=v106_scalar,old_t=v106_table,old_b=v106_bytes,old_r=v106_rejected;
    unsigned ic=locals[idx],nb=locals[lim],fr=locals[flag],xr=locals[a];
    rr(0x39,ic,nb);jump(0x83,final);
    mov(2,nb);rr(0x29,2,ic);
    constant(11,key);rr(0x39,reverse?11:fr,reverse?fr:11);
    size_t false_arm=near_cond(op.op==EQ?0x85:op.op==NE?0x84:0x83);
    v102_dot(&yes);size_t after=v89_skip();patch_near(false_arm,n);
    v102_dot(&no);patch_near(after,n);mov(xr,0);
    constant(fr,stable);
    if(copies>1){v103_exponent(nb,copies,scale);rr(0x85,2,2);}else small_imm(2,5,1);
    size_t one=near_cond(0x84);
    v102_power(xr,scale,&tail);patch_near(one,n);
    mov(ic,nb);
    size_t bytes=n-first;
    if(bytes>(power_v104?1536u:1024u)||v102_bytes+bytes>8192){
        n=first;nf=fix;v104_tables=old_tables;v104_table_bytes=old_table_bytes;v104_zero_bias=old_zero_bias;
        v105_tables=old_ct;v105_bytes=old_cb;v105_old_bytes=old_ob;v105_even=old_ce;v105_fallback=old_cf;
        v106_direct=old_d;v106_scalar=old_s;v106_table=old_t;v106_bytes=old_b;v106_rejected=old_r;
        if(compress_v105&&power_v104){power_v104=0;size_t result=v102_phase_loop(start);power_v104=1;if(result)v105_fallback++;return result;}
        return 0;
    }
    v102_phases++;v102_bytes+=(unsigned)bytes;
    if(copies>1){v103_groups++;v103_fused+=copies;if(chain_v103_stats)fprintf(stderr,"V103_CHAIN copies=%u scale=%llu bytes=%zu\n",copies,(unsigned long long)scale,bytes);}
    if(phase_v102_stats)fprintf(stderr,"V102_PHASE stable=%llu scale=%llu bytes=%zu\n",(unsigned long long)stable,(unsigned long long)scale,bytes);
    return final-start;
}
static size_t matrix_time_jump(size_t start){
    if(!matrix_jump||(!recurrence_v101&&matrix_emitted)||(recurrence_v101&&(v101_loops>=32||v101_bytes>=16384))||!optimize||!strength_reduce||!direct_regs||
       !hoist_invariants||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||end-p>MATRIX_LIMIT||idx==lim||
       local_types[idx]!=U64||local_types[lim]!=U64)return 0;
    if(bench_kernel&&timer_end>start&&timer_end<end)return 0;
    for(size_t j=0;j<ni;j++)if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end){
        if(recurrence_v101&&ir[j].op==JMP&&ir[j].arg==j+1&&j>=start&&j<end)continue;
        return 0;
    }
    Fusion env[VMAX]={0},st[SMAX];unsigned written=0;
    for(size_t j=0;j<nv;j++){env[j].coeff[j]=1;env[j].mask=1u<<j;}
    size_t d=0;int tail=0;
    while(p<end){
        if(!d){
            size_t q=p;
            if(pair_increment(&q,end,idx)&&match_ir(&q,end,JMP,start)&&q==end){tail=1;break;}
        }
        Ins x=ir[p++];
        if(recurrence_v101&&!d&&x.op==JMP&&x.arg==p)continue;
        if(x.op==ICON){if(d>=SMAX)return 0;st[d++]=(Fusion){{0},x.arg,0};}
        else if(x.op==LOAD&&local_types[x.arg]==U64){
            if(d>=SMAX)return 0;
            st[d++]=env[x.arg];
        }else if(x.op==STORE){
            if(d!=1||x.arg==idx||x.arg==lim||local_types[x.arg]!=U64)return 0;
            env[x.arg]=st[--d];written|=1u<<x.arg;
        }else{
            if(d<2||x.arg!=U64||(x.op!=ADD&&x.op!=SUB&&x.op!=MUL)||
               !fusion_binary(&st[d-2],&st[d-1],x.op))return 0;
            d--;
        }
    }
    if(!tail||d||!written)return 0;
    unsigned state=written;
    for(size_t j=0;j<nv;j++)if(written&(1u<<j)){
        if(!recurrence_v101&&(env[j].mask&~(written|(1u<<idx))))return 0;
        if(recurrence_v101)state|=env[j].mask;
        if(env[j].mask&(1u<<idx))state|=1u<<idx;
    }
    unsigned ids[MATRIX_DIM-1],regs[MATRIX_DIM-1],k=0;
    for(unsigned j=0;j<nv;j++)if(state&(1u<<j)){
        if(k==MATRIX_DIM-1)return 0;
        ids[k]=j;regs[k++]=locals[j];
    }
    if(k<2)return 0; /* leave scalar affine to existing V81 */
    if(state&(1u<<idx))env[idx].bias=1;
    unsigned dim=k+1;
    JumpMatrix a={0};
    for(unsigned i=0;i<k;i++){
        for(unsigned j=0;j<k;j++)a.a[i][j]=env[ids[i]].coeff[ids[j]];
        a.a[i][k]=env[ids[i]].bias;
    }
    a.a[k][k]=1;
    JumpMatrix ident=matrix_identity(dim),delta=a;
    for(unsigned i=0;i<dim;i++)delta.a[i][i]--;
    JumpMatrix square=matrix_product(delta,delta,dim),cube=matrix_product(square,delta,dim);
    int degree=matrix_zero(&square)?1:matrix_zero(&cube)?2:0;
    size_t budget_start=n,budget_fixes=nf;
    matrix_emitted=1;
    unsigned ic=locals[idx],nb=locals[lim];
    rr(0x39,ic,nb);jump(0x83,end);
    mov(2,nb);rr(0x29,2,ic);
    unsigned powers=0,fa=0,fb=0,aliases=0;
    int fib=matrix_compact&&fib_shape(&a,k,&fa,&fb,&aliases);
    int runtime2=recurrence_v101&&!fib&&!degree&&k==2;
    int single=recurrence_v101&&degree==1&&!(state&(1u<<idx))&&!(written&(written-1));
    int cayley=v125_cayley&&(fib||(runtime2&&v125_coupled(&a,k)));
    if(fib){
        if(cayley)v125_emit(&a,regs[fa],regs[fb],1);
        else fib_emit(regs[fa],regs[fb]);
        for(unsigned z=0;z<k;z++)if(aliases&(1u<<z))mov(regs[z],regs[fb]);
    }else if(single){
        unsigned row=0;while(!(written&(1u<<ids[row])))row++;
        matrix_dot(delta.a[row],regs,k);multiply_reg(0,2);rr(0x01,regs[row],0);
    }else if(degree){
        matrix_closed(&delta,&square,regs,k,degree);
    }else if(runtime2){
        if(cayley)v125_emit(&a,regs[0],regs[1],0);
        else v101_runtime2(&a,regs);
    }else{
        size_t done[64];unsigned nd=0;
        for(unsigned bit=0;bit<64;bit++){
            if(!memcmp(&a,&ident,sizeof(a)))break;
            JumpMatrix next=matrix_product(a,a,dim);
            powers++;
            /* Repeated squaring reached an idempotent map. Any
             * remaining nonzero exponent applies it exactly once. */
            if(!memcmp(&a,&next,sizeof(a))){matrix_apply(&a,regs,k);break;}
            OP(0x48,0xd1,0xea); /* shr rdx,1, CF=selected bit */
            size_t skip=near_cond(0x83);
            matrix_apply(&a,regs,k);patch_near(skip,n);
            if(bit!=63){rr(0x85,2,2);done[nd++]=near_cond(0x84);}
            a=next;
        }
        for(unsigned j=0;j<nd;j++)patch_near(done[j],n);
    }
    mov(ic,nb);
    if((matrix_budget&&n-budget_start>2048)||(recurrence_v101&&v101_bytes+n-budget_start>16384)){
        if(matrix_stats)fprintf(stderr,"MATRIX_BUDGET rejected bytes=%zu limit=2048\n",n-budget_start);
        n=budget_start;nf=budget_fixes;matrix_emitted=0;return 0;
    }
    if(cayley)v125_cayley_sites++;
    if(recurrence_v101){
        v101_loops++;v101_runtime+=runtime2;v101_closed+=degree!=0;v101_bytes+=(unsigned)(n-budget_start);
        if(recurrence_v101_stats)fprintf(stderr,"V101_LOOP states=%u degree=%d runtime2=%d single=%d bytes=%zu\n",k,degree,runtime2,single,n-budget_start);
    }
    if(fib&&(matrix_stats||auto_v89_stats))fprintf(stderr,"V89_FIB_COMPACT states=%u cutoff=8 bytes=%zu\n",k,n-budget_start);
    if(matrix_stats&&!fib)fprintf(stderr,"MATRIX_JUMP states=%u degree=%d powers=%u\n",k,degree,powers);
    return end-start;
}
/* V108 portable native GF(2) lowering. Fixed (13,7,17) operator
 * with independently proven annihilator and period 2^64-1.
 * Emit powers of T and T^-1 as polynomial residues. Apply selected
 * polynomials to state by scalar Krylov evaluation, no optional ISA.
 * All scratch registers disjoint from the local bank. */
#define V108_RED UINT64_C(0x013ed4a358913201)
static uint64_t v108_mul(uint64_t a,uint64_t b){
    uint64_t z=0;
    while(b){if(b&1)z^=a;b>>=1;a=(a<<1)^((0-(a>>63))&V108_RED);}
    return z;
}
static void v108_shift(unsigned reg,unsigned k,int right){
    if(k){rex(0,reg);emit(0xc1);emit((right?0xe8:0xe0)|(reg&7));emit(k);}
}
static void v108_step(unsigned reg,int inverse){
    static const unsigned fk[]={13,7,17},bk[]={17,34,7,14,28,56,13,26,52};
    unsigned count=inverse?9:3;
    for(unsigned j=0;j<count;j++){
        mov(11,reg);v108_shift(11,inverse?bk[j]:fk[j],inverse?(j>=2&&j<=5):j==1);rr(0x31,reg,11);
    }
}
/* V111 fixed-width exponent windows. At position j, table[d]
 * is T^(d*2^(w*j)) in GF(2)[T]/annihilator. One Krylov
 * application per nonzero digit. Width 2 or 4; powers remain
 * exact for all unsigned exponents, no optional instruction set.
 * Window extraction clears the entire digit from RDX; BSF
 * skips zero windows. Data is immutable and branch-skipped. */
static void v111_table(uint64_t p,unsigned w){
    for(unsigned j=0;j<64;j+=w){
        uint64_t q=1;
        for(unsigned d=0;d<(1u<<w);d++){imm(q,8);q=v108_mul(q,p);}
        p=q;
    }
}
static void v111_select_digit(unsigned w){
    /* RCX = lowest set bit rounded down to a window boundary. */
    OP(0x48,0x0f,0xbc,0xca);
    small_imm(1,4,0-(uint64_t)w);
    mov(0,2);OP(0x48,0xd3,0xe8);small_imm(0,4,(1u<<w)-1);
    constant(11,(1u<<w)-1);OP(0x49,0xd3,0xe3);
    OP(0x49,0xf7,0xd3);rr(0x21,2,11);
    v108_shift(1,w==2?1:2,0);rr(0x01,0,1);
    OP(0x48,0x8b,0x04,0xc7);
}
/* V112 position-independent assembler template, byte-verified in CI.
 * RDX nonzero exponent, RDI bit-power table. Result RAX, RDX consumed.
 * Clobbers RAX/RCX/RSI/R11/XMM0..3; local register bank untouched.
 * Exact Barrett reduction with RED and reciprocal MU. */
static const unsigned char v112_compose_code[]={0xbe,0x01,0x00,0x00,0x00,0x48,0x0f,0xbc,0xca,0x4c,0x8b,0x1c,0xcf,0x66,0x48,0x0f,0x6e,0xc6,0x66,0x49,0x0f,0x6e,0xcb,0x66,0x0f,0x3a,0x44,0xc1,0x00,0x66,0x48,0x0f,0x7e,0xc0,0x66,0x0f,0x6f,0xd8,0x66,0x0f,0x73,0xdb,0x08,0x66,0x48,0x0f,0x7e,0xd9,0x48,0x89,0xce,0x48,0xc1,0xee,0x3f,0x48,0x0f,0xa4,0xc1,0x01,0x66,0x48,0x0f,0x6e,0xc9,0x48,0xb8,0xdc,0x96,0x74,0x41,0xcd,0xd0,0x3f,0x01,0x66,0x48,0x0f,0x6e,0xd0,0x66,0x0f,0x3a,0x44,0xca,0x00,0x66,0x0f,0x73,0xd9,0x08,0x66,0x49,0x0f,0x7e,0xcb,0x49,0x31,0xcb,0x48,0xf7,0xde,0x48,0x21,0xc6,0x49,0x31,0xf3,0x49,0xd1,0xeb,0x66,0x48,0x0f,0x7e,0xd8,0x48,0xc1,0xe8,0x3f,0x48,0xc1,0xe0,0x3f,0x49,0x09,0xc3,0x66,0x49,0x0f,0x6e,0xcb,0x48,0xb8,0x01,0x32,0x91,0x58,0xa3,0xd4,0x3e,0x01,0x66,0x48,0x0f,0x6e,0xd0,0x66,0x0f,0x3a,0x44,0xca,0x00,0x66,0x0f,0xef,0xc1,0x66,0x48,0x0f,0x7e,0xc6,0x66,0x0f,0x73,0xd8,0x08,0x66,0x48,0x0f,0x7e,0xc1,0x4c,0x31,0xd9,0x83,0xe1,0x01,0x48,0xf7,0xd9,0x48,0x21,0xc1,0x48,0x31,0xce,0x48,0x8d,0x4a,0xff,0x48,0x21,0xca,0x0f,0x85,0x3d,0xff,0xff,0xff,0x48,0x89,0xf0};
static size_t v112_hardware_path(unsigned x){
    size_t first=n,skip[8];unsigned ns=0;
    /* Avoid CPUID and composition overhead for sparse exponents.
     * Seven successful clear-low-bit operations leave a nonzero
     * remainder exactly when at least eight bits were set. */
    mov(0,2);
    for(unsigned j=0;j<7;j++){
        mov(11,0);small_imm(11,5,1);rr(0x21,0,11);
        skip[ns++]=near_cond(0x84);
    }
    /* V115 lazy per-process cache, dedicated stack slot:
     * 0 unknown, 1 absent, 3 present. No CPUID for sparse or zero
     * trips. The first query stays within the computation boundary.
     * Save RBX and RDX exactly as V112, access slot only after pop. */
    size_t ready=0;
    if(v115_active){
        stackmem(0x8b,1,v115_slot);rr(0x85,1,1);ready=near_cond(0x85);
    }
    OP(0x53,0x52); /* save RBX local and exponent RDX */
    constant(0,1);OP(0x0f,0xa2);OP(0x5a,0x5b);
    if(v112_mask)OP(0x31,0xc9);
    if(v115_active){
        small_imm(1,4,2);small_imm(1,0,1);
        stackmem(0x89,1,v115_slot);patch_near(ready,n);v115_sites++;
    }
    OP(0xf7,0xc1);imm(2,4);skip[ns++]=near_cond(0x84);
    for(size_t j=0;j<sizeof(v112_compose_code);j++)emit(v112_compose_code[j]);
    mov(6,x);OP(0x31,0xc9);
    size_t loop=n;
    mov(11,1);rr(0x31,11,6);OP(0xa8,1);rex(1,11);OP(0x0f,0x45);emit(0xcb);
    OP(0x48,0xd1,0xe8);size_t done=near_cond(0x84);
    v108_step(6,0);size_t next=v89_skip();patch_near(next,loop);
    patch_near(done,n);mov(x,1);
    size_t out=v89_skip();
    for(unsigned j=0;j<ns;j++)patch_near(skip[j],n);
    v112_paths++;v112_code_bytes+=(unsigned)(n-first);
    return out;
}
/* V113 count nonzero 4-bit windows in a baseline x86-64 word.
 * Collapse each nibble to bit zero, sum the two nibble flags per
 * byte, then horizontal sum via multiplication. The total <=16
 * so no byte carry contaminates the high byte. No CPUID, POPCNT,
 * BMI or AVX. RDX (original exponent) and the local bank survive.
 * RAX/RCX/R11 scratch; RSI/RDI hold the two totals. */
static void v113_window_count(unsigned dst,int inverse){
    mov(0,2);if(inverse)OP(0x48,0xf7,0xd0);
    mov(1,0);v108_shift(1,1,1);rr(0x09,0,1);
    mov(1,0);v108_shift(1,2,1);rr(0x09,0,1);
    constant(11,UINT64_C(0x1111111111111111));rr(0x21,0,11);
    mov(1,0);v108_shift(1,4,1);rr(0x01,0,1);
    constant(11,UINT64_C(0x0303030303030303));rr(0x21,0,11);
    constant(11,UINT64_C(0x0101010101010101));multiply_reg(0,11);
    v108_shift(0,56,1);mov(dst,0);
}
static void v113_direction(void){
    v113_window_count(6,0);v113_window_count(7,1);
    rr(0x39,6,7); /* unsigned forward windows versus inverse windows */
}
static size_t v115_match(size_t start,uint64_t *out_idx,uint64_t *out_lim,uint64_t *out_state){
    if(!v108_enabled||start<prefix)return 0;
    size_t p=start;uint64_t idx,lim,end64,state;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end>=ni||end<=p||idx==lim||local_types[idx]!=U64||local_types[lim]!=U64||
       (bench_kernel&&timer_end>start&&timer_end<end))return 0;
    if(!read_ir(&p,end,LOAD,&state)||state==idx||state==lim||local_types[state]!=U64)return 0;
    p--;
    for(unsigned j=0;j<3;j++){
        if(!match_ir(&p,end,LOAD,state)||!match_ir(&p,end,LOAD,state)||
           !match_ir(&p,end,j==1?SHR64:SHL64,j==0?13:j==1?7:17)||
           !match_ir(&p,end,XOR,U64)||!match_ir(&p,end,STORE,state))return 0;
    }
    if(!pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    for(size_t j=0;j<ni;j++)if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    *out_idx=idx;*out_lim=lim;*out_state=state;return end-start;
}
/* Near-power exact residues T^(2^k+d), k=8..63, d=-32..31.
 * One immutable table per translation unit; no training or seed dependence. */
static void v116_gf2_near_table(unsigned stride,unsigned radius){
    uint64_t inv=(UINT64_C(1)<<63)|(V108_RED>>1),back=1,p=2;
    for(unsigned j=0;j<radius;j++)back=v108_mul(back,inv);
    for(unsigned j=0;j<64;j++){
        if(j>=8){
            uint64_t q=v108_mul(p,back);
            for(unsigned d=0;d<2*radius;d++){if(d%stride==0)imm(q,8);q=v108_mul(q,2);}
        }
        p=v108_mul(p,p);
    }
}
/* Compose only adjacent identical recognized loops separated by an
 * exact zero reset. Every intermediate counter/state is unobservable;
 * reject external edges into the removed interval and timer crossings. */
static unsigned v116_gf2_chain(size_t start,size_t *end,uint64_t idx,uint64_t lim,uint64_t state){
    unsigned copies=1;
    while(copies<8){
        size_t p=*end;
        if(p+2>=ni||ir[p].op!=ICON||ir[p].arg!=0||ir[p+1].op!=STORE||ir[p+1].arg!=idx)break;
        uint64_t a,b,c;
        size_t len=v115_match(p+2,&a,&b,&c);
        if(!len||a!=idx||b!=lim||c!=state)break;
        size_t next=p+2+len;
        if(bench_kernel&&timer_end>start&&timer_end<next)break;
        int safe=1;
        for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP){
            size_t to=(size_t)ir[j].arg;
            if(to>start&&to<next&&(j<start||j>=next)){safe=0;break;}
        }
        if(!safe)break;
        *end=next;copies++;
    }
    return copies;
}
/* The cyclic basis B=[1,T(1),...,T^63(1)] conjugates T
 * to multiplication by z modulo the independently proven V108_RED.
 * Build and invert B exactly, then emit shared lookup tables. */
static uint64_t v116_field_step(uint64_t x){
    x^=x<<13;x^=x>>7;x^=x<<17;return x;
}
/* R05: actual assembled and standalone-tested GFNI+AVX2 transform.
 * RAX input/output, R11 matrix pointer; RCX/R11/YMM0..4 scratch.
 * RDX (exponent), RDI (polynomial table) and local bank preserved.
 * Guard checks CPUID max leaf, PCLMUL, AVX, OSXSAVE, XCR0[2:1],
 * AVX2 and GFNI before any optional vector instruction. */
static const unsigned char v122_transform_code[]={0xc5,0xfd,0xef,0xc0,0xc5,0xf5,0xef,0xc9,0xb9,0x08,0x00,0x00,0x00,0xc4,0xe1,0xf9,0x6e,0xd0,0xc4,0xe2,0x7d,0x78,0xd2,0xc4,0xc3,0xed,0xce,0x1b,0x00,0xc5,0xfd,0xef,0xc3,0xc4,0xc3,0xed,0xce,0x5b,0x20,0x00,0xc5,0xf5,0xef,0xcb,0x48,0xc1,0xe8,0x08,0x49,0x83,0xc3,0x40,0xff,0xc9,0x75,0xd5,0xc4,0xc1,0x7e,0x6f,0x23,0xc4,0xe2,0x7d,0x00,0xc4,0xc4,0xe2,0x75,0x00,0xcc,0xc4,0xe3,0x7d,0x39,0xc2,0x01,0xc5,0xe9,0x73,0xfa,0x02,0xc5,0xf9,0xeb,0xc2,0xc4,0xe3,0x7d,0x39,0xca,0x01,0xc5,0xe9,0x73,0xfa,0x02,0xc5,0xf1,0xeb,0xca,0xc5,0xf9,0x7e,0xc0,0xc5,0xf9,0x7e,0xc9,0x48,0xc1,0xe1,0x20,0x48,0x09,0xc8,0xc5,0xf8,0x77};
static const unsigned char v122_guard_code[]={0x53,0x52,0x31,0xc0,0x0f,0xa2,0x83,0xf8,0x07,0x72,0x42,0xb8,0x01,0x00,0x00,0x00,0x0f,0xa2,0x81,0xe1,0x02,0x00,0x00,0x18,0x81,0xf9,0x02,0x00,0x00,0x18,0x75,0x2d,0x31,0xc9,0x0f,0x01,0xd0,0x83,0xe0,0x06,0x83,0xf8,0x06,0x75,0x20,0xb8,0x07,0x00,0x00,0x00,0x31,0xc9,0x0f,0xa2,0xf7,0xc3,0x20,0x00,0x00,0x00,0x74,0x0f,0xf7,0xc1,0x00,0x01,0x00,0x00,0x74,0x07,0xb9,0x03,0x00,0x00,0x00,0xeb,0x05,0xb9,0x01,0x00,0x00,0x00,0x5a,0x5b};
static size_t v122_field_transform(unsigned src_reg,unsigned dst){
    mov(0,src_reg);OP(0x4c,0x8d,0x1d);size_t address=n;imm(0,4);
    for(size_t j=0;j<sizeof(v122_transform_code);j++)emit(v122_transform_code[j]);
    mov(dst,0);return address;
}
static void v116_field_tables(unsigned width){
    uint64_t dec[64],enc[64],basis[64]={0},coord[64]={0},x=1;
    for(unsigned j=0;j<64;j++){
        dec[j]=x;uint64_t y=x,c=UINT64_C(1)<<j;
        while(y){
            unsigned k=(unsigned)__builtin_ctzll(y);
            if(!basis[k]){basis[k]=y;coord[k]=c;break;}
            y^=basis[k];c^=coord[k];
        }
        if(!y)fail("GF2 cyclic basis rank");
        x=v116_field_step(x);
    }
    for(unsigned j=0;j<64;j++){
        uint64_t y=UINT64_C(1)<<j,c=0,check=0;
        while(y){unsigned k=(unsigned)__builtin_ctzll(y);if(!basis[k])fail("GF2 inverse basis");y^=basis[k];c^=coord[k];}
        enc[j]=c;
        for(unsigned k=0;k<64;k++)if((c>>k)&1)check^=dec[k];
        if(check!=(UINT64_C(1)<<j))fail("GF2 basis inverse");
    }
    uint64_t check=0;
    for(unsigned j=0;j<64;j++)if((V108_RED>>j)&1)check^=dec[j];
    if(check!=x)fail("GF2 field relation");
    for(unsigned dir=0;dir<2;dir++){
        const uint64_t *cols=dir?dec:enc;
        if(dir)v116_field_decode_at=n;else v116_field_encode_at=n;
        if(v116_gf2_near>=14){
            for(unsigned j=0;j<8;j++)for(unsigned o=0;o<8;o++){
                uint64_t m=0;
                for(unsigned r=0;r<8;r++)for(unsigned k=0;k<8;k++)
                    m|=((cols[8*j+k]>>(8*o+r))&1)<<(8*(7-r)+k);
                imm(m,8);
            }
            for(unsigned j=0;j<32;j++)emit(j%16==0?0:j%16==1?8:128);
            continue;
        }
        for(unsigned j=0;j<64;j+=width)for(unsigned a=0;a<(1u<<width);a++){
            uint64_t v=0;for(unsigned k=0;k<width;k++)if((a>>k)&1)v^=cols[j+k];imm(v,8);
        }
    }
}
static size_t v116_field_transform(unsigned src_reg,unsigned dst,unsigned width){
    /* RDI holds the polynomial table; preserve it on the stack.
     * RAX/RSI/R11 scratch; exponent RDX and source locals untouched. */
    OP(0x57);mov(6,src_reg);rr(0x31,0,0);
    OP(0x48,0x8d,0x3d);size_t address=n;imm(0,4);
    for(unsigned j=0;j<64/width;j++){
        mov(11,6);small_imm(11,4,(1u<<width)-1);
        OP(0x4a,0x33,0x84,0xdf);imm(j*(1u<<width)*8u,4);
        if(j+1<64/width)v108_shift(6,width,1);
    }
    mov(dst,0);OP(0x5f);return address;
}
/* R06: apply a nonzero exponent mask to a state using the existing
 * scalar Krylov polynomial representation. RDI table, RDX mask;
 * RAX/RCX/RSI/R11 scratch. No optional ISA or feature probe. */
static void v123_apply_mask(unsigned x){
    size_t outer=n;
    OP(0x48,0x0f,0xbc,0xc2);OP(0x48,0x8b,0x04,0xc7);
    mov(6,x);OP(0x31,0xc9);
    size_t inner=n;
    mov(11,1);rr(0x31,11,6);OP(0xa8,1);rex(1,11);OP(0x0f,0x45);emit(0xcb);
    OP(0x48,0xd1,0xe8);size_t done=near_cond(0x84);
    v108_step(6,0);size_t next=v89_skip();patch_near(next,inner);
    patch_near(done,n);mov(x,1);
    mov(11,2);small_imm(11,5,1);rr(0x21,2,11);
    size_t back=near_cond(0x85);patch_near(back,outer);
}
static size_t v108_loop(size_t start){
    uint64_t idx,lim,state;
    if(v108_loops>=8)return 0;
    size_t count=v115_match(start,&idx,&lim,&state);if(!count)return 0;
    size_t end=start+count;
    unsigned x=locals[state],i=locals[idx],bound=locals[lim];
    int eligible=v109_active&&!v111_window&&!v112_pclmul&&!v113_adaptive&&!v114_general;
    int near_mode=eligible?v116_gf2_near:0;
    unsigned copies=1;
    if(eligible&&v116_gf2_fuse&&!near_mode){
        copies=v116_gf2_chain(start,&end,idx,lim,state);
        if(copies>1){near_mode=v116_gf2_fuse>=2?10:3;v116_gf2_groups++;v116_gf2_fused+=copies-1;}
        else if(v116_gf2_fuse==2||v116_gf2_fuse==4)near_mode=10;
    }
    unsigned field_width=near_mode==11?4u:near_mode>=12?8u:0u;
    if(!v116_field_active)field_width=0;
    unsigned near_stride=(near_mode==7||near_mode==10)?8u:(near_mode==5||near_mode==6)?4u:1u;
    unsigned near_radius=near_mode==10?256u:32u;
    unsigned near_bytes=56u*(2*near_radius/near_stride)*8u;
    int near_window=near_mode==4||near_mode==6;
    int adaptive=v109_active&&(v113_adaptive||near_window)&&!v111_window&&!v112_pclmul;
    unsigned window=adaptive?4u:(v109_active?v111_window:0);
    unsigned table_bytes=window?(64/window)*(1u<<window)*16:1024;
    if(window&&v111_bytes+table_bytes>32768){window=0;if(adaptive)v113_budget_fallback++;adaptive=0;}
    if(!window)table_bytes=1024;
    size_t first=n,zero_fused=0;
    if(copies>1){
        /* first=max(0,bound-i), then copies-1 full trips.  Fold
         * carry back because 2^64 == 1 modulo 2^64-1.
         * The all-ones residue is the identity, as is zero.
         * No original counter is modified until final settlement. */
        rr(0x31,2,2);rr(0x39,i,bound);size_t no_first=near_cond(0x83);
        mov(2,bound);rr(0x29,2,i);patch_near(no_first,n);
        for(unsigned j=1;j<copies;j++){rr(0x01,2,bound);OP(0x48,0x83,0xd2,0x00);}
        rr(0x85,2,2);zero_fused=near_cond(0x84);
    }else{
        rr(0x39,i,bound);jump(0x83,end);
        mov(2,bound);rr(0x29,2,i);
    }
    size_t identity,inv_done,fwd_done,inv_addr,fwd_addr,loop,back;
    size_t near_addr=0,near_outer=0,signed_done=0,signed_inv_addr=0;
    if(v109_active){
        /* Keep measured small direct thresholds. For long trips choose
         * the direction with fewer selected polynomial applications.
         * Count at most 33 set bits using baseline x86-64, no CPUID.
         * n + (period-n) = UINT64_MAX, so the two counts sum to 64. */
        cmp_imm(2,256);size_t fwd_large=near_cond(0x87);
        loop=n;v108_step(x,0);small_imm(2,5,1);
        back=near_cond(0x85);patch_near(back,loop);fwd_done=v89_skip();
        patch_near(fwd_large,n);
        mov(0,2);OP(0x48,0xf7,0xd0);cmp_imm(0,32);
        size_t inv_large=near_cond(0x87);
        mov(2,0);rr(0x85,2,2);identity=near_cond(0x84);
        loop=n;v108_step(x,1);small_imm(2,5,1);
        back=near_cond(0x85);patch_near(back,loop);inv_done=v89_skip();
        patch_near(inv_large,n);
        if(near_mode&&(!window||near_window)&&(near_mode>=2||!v116_gf2_sites)&&
           (v116_gf2_table_at||n+near_bytes+(near_mode==1?4096:8192)<CMAX)){
            /* RDX > 256. BSR gives floor(log2(n)); choose lower
             * power for offsets 0..31, upper for -32..-1. */
            size_t sparse_skip=0;
            if(near_mode==10&&v116_gf2_fuse>=3){
                /* A power of two needs exactly one existing table
                 * polynomial. Avoid wide lookup and correction for it.
                 * Other candidates retain the old signed radius check. */
                mov(11,2);small_imm(11,5,1);rr(0x85,11,2);
                sparse_skip=near_cond(0x84);
            }
            OP(0x48,0x0f,0xbd,0xca);
            constant(0,1);OP(0x48,0xd3,0xe0);
            mov(11,2);rr(0x29,11,0);
            cmp_imm(11,near_radius-1);size_t index=near_cond(0x86);
            rr(0x29,0,11);cmp_imm(0,near_radius);size_t fallback=near_cond(0x87);
            cmp_imm(1,63);size_t overflow=near_cond(0x84);
            small_imm(1,0,1);OP(0x48,0xf7,0xd8);mov(11,0);
            patch_near(index,n);
            small_imm(11,0,near_radius);
            /* Factor T^(2^k+d) into a stored stride-aligned residue
             * and 0..stride-1 forward steps. Signed d was biased by
             * 32, which is divisible by every supported stride. */
            if(near_stride>1){mov(2,11);small_imm(2,4,near_stride-1);v108_shift(11,near_stride==4?2:3,1);}
            small_imm(1,5,8);v108_shift(1,near_mode==10||near_stride==1?6:near_stride==4?4:3,0);rr(0x01,1,11);
            OP(0x48,0x8d,0x3d);near_addr=n;imm(0,4);
            OP(0x48,0x8d,0x3c,0xcf); /* lea rdi,[rdi+rcx*8] */
            if(near_stride>1){
                rr(0x85,2,2);size_t no_correction=near_cond(0x84);
                size_t correction=n;v108_step(x,0);small_imm(2,5,1);
                size_t repeat=near_cond(0x85);patch_near(repeat,correction);patch_near(no_correction,n);
            }
            if(window)small_imm(7,5,8); /* digit 1 is at table base+8 */
            constant(2,1);near_outer=v89_skip();
            patch_near(fallback,n);patch_near(overflow,n);
            if(sparse_skip)patch_near(sparse_skip,n);
            v116_gf2_sites++;
        }
        size_t dense;
        if(adaptive){v113_direction();dense=near_cond(0x87);v113_selectors++;}
        else{
            mov(0,2);OP(0x31,0xc9);
            size_t count_loop=n;
            mov(11,0);small_imm(11,5,1);rr(0x21,0,11);
            small_imm(1,0,1);cmp_imm(1,33);dense=near_cond(0x83);
            rr(0x85,0,0);back=near_cond(0x85);patch_near(back,count_loop);
        }
        OP(0x48,0x8d,0x3d);fwd_addr=n;imm(0,4);
        if(v123_signed&&near_mode==10&&v116_gf2_fuse==4&&!window&&!adaptive){
            /* This block is reached only after the existing near-power
             * dispatch and forward binary direction selection. Keep
             * sparse masks and high-bit inputs on the original path.
             * For d<2^63: a=d>>1, b=d+a, q=a^b,
             * p=b&q, m=a&q; p-m=d, no 65-bit overflow.
             * Skip if there is no negative digit. RCX currently holds
             * the already-computed binary popcount; threshold is an
             * untrained conservative heuristic, not a timing claim. */
            cmp_imm(1,8);size_t sparse=near_cond(0x82);
            rr(0x85,2,2);size_t high=near_cond(0x88);
            mov(0,2);v108_shift(0,1,1);
            mov(11,2);rr(0x01,11,0);
            mov(1,11);rr(0x31,1,0);
            rr(0x21,0,1);size_t no_negative=near_cond(0x84);
            rr(0x21,11,1);mov(2,11);
            OP(0x50); /* save nonzero negative mask; balanced before exit */
            v123_apply_mask(x);
            OP(0x5a); /* RDX = negative mask */
            OP(0x48,0x8d,0x3d);signed_inv_addr=n;imm(0,4);
            v123_apply_mask(x);
            signed_done=v89_skip();v123_signed_sites++;
            patch_near(no_negative,n);patch_near(high,n);patch_near(sparse,n);
        }
        size_t to_table=v89_skip();
        patch_near(dense,n);OP(0x48,0xf7,0xd2);
        OP(0x48,0x8d,0x3d);inv_addr=n;imm(0,4);
        patch_near(to_table,n);v109_gf2_sparse++;
    }else{
        rr(0x85,2,2);size_t forward=near_cond(0x89);
        OP(0x48,0xf7,0xd2);
        rr(0x85,2,2);identity=near_cond(0x84);
        cmp_imm(2,32);size_t inv_large=near_cond(0x87);
        loop=n;v108_step(x,1);small_imm(2,5,1);
        back=near_cond(0x85);patch_near(back,loop);inv_done=v89_skip();
        patch_near(inv_large,n);
        OP(0x48,0x8d,0x3d);inv_addr=n;imm(0,4);
        size_t to_table=v89_skip();
        patch_near(forward,n);
        cmp_imm(2,256);size_t fwd_large=near_cond(0x87);
        loop=n;v108_step(x,0);small_imm(2,5,1);
        back=near_cond(0x85);patch_near(back,loop);fwd_done=v89_skip();
        patch_near(fwd_large,n);
        OP(0x48,0x8d,0x3d);fwd_addr=n;imm(0,4);
        patch_near(to_table,n);
    }
    size_t hw_done=0;
    if(v109_active&&v112_pclmul&&!window)hw_done=v112_hardware_path(x);
    size_t field_done=0,field_encode=0,field_decode=0;
    if(field_width&&(!window)&&(v116_field_encode_at||n+(v116_gf2_near>=14?1088:65536)<CMAX)){
        /* Lazy CPUID: cache 1=absent, 3=present. Only the new mode
         * allocates this slot. Optional instruction path is fenced. */
        if(near_outer){patch_near(near_outer,n);near_outer=0;}
        stackmem(0x8b,1,v116_field_slot);rr(0x85,1,1);size_t ready=near_cond(0x85);
        if(near_mode>=14){
            if(near_mode==15)constant(1,1);
            else for(size_t j=0;j<sizeof(v122_guard_code);j++)emit(v122_guard_code[j]);
        }else{
            OP(0x53,0x52);constant(0,1);OP(0x0f,0xa2);OP(0x5a,0x5b);
            if(near_mode==13)OP(0x31,0xc9);
            small_imm(1,4,2);small_imm(1,0,1);
        }
        stackmem(0x89,1,v116_field_slot);patch_near(ready,n);
        OP(0xf7,0xc1);imm(2,4);size_t absent=near_cond(0x84);
        field_encode=near_mode>=14?v122_field_transform(x,6):v116_field_transform(x,6,field_width);
        size_t compose=n;
        /* Reuse the exact V112 BSF/load and Barrett multiply core.
         * Skip its initial 5-byte identity load and final backedge. */
        for(size_t j=5;j<187;j++)emit(v112_compose_code[j]);
        OP(0x48,0x8d,0x4a,0xff);rr(0x21,2,1);
        size_t more=near_cond(0x85);patch_near(more,compose);
        field_decode=near_mode>=14?v122_field_transform(6,x):v116_field_transform(6,x,field_width);
        field_done=v89_skip();patch_near(absent,n);v116_field_sites++;
    }
    size_t outer=n;
    if(near_outer)patch_near(near_outer,outer);
    if(window)v111_select_digit(window);
    else{OP(0x48,0x0f,0xbc,0xc2);OP(0x48,0x8b,0x04,0xc7);}
    mov(6,x);OP(0x31,0xc9);
    size_t inner=n;
    if(near_mode==8||near_mode==9){
        /* Process 4 or 8 coefficients from AL, shift once per block.
         * Zero high coefficients leave the accumulator unchanged.
         * The final block may execute up to width extra Krylov steps;
         * only the accumulated result is observable. */
        unsigned width=near_mode==8?4:8;
        for(unsigned j=0;j<width;j++){
            mov(11,1);rr(0x31,11,6);OP(0xa8,1u<<j);
            rex(1,11);OP(0x0f,0x45);emit(0xcb);
            v108_step(6,0);
        }
        v108_shift(0,width,1);size_t again=near_cond(0x85);patch_near(again,inner);
    }else{
        if(window||near_mode==3||near_mode>=5){
            mov(11,1);rr(0x31,11,6);OP(0xa8,1);rex(1,11);OP(0x0f,0x45);emit(0xcb);
        }else{OP(0xa8,1);size_t skip=near_cond(0x84);rr(0x31,1,6);patch_near(skip,n);}
        OP(0x48,0xd1,0xe8);size_t inner_done=near_cond(0x84);
        v108_step(6,0);size_t next=v89_skip();patch_near(next,inner);
        patch_near(inner_done,n);
    }
    mov(x,1);
    if(window)rr(0x85,2,2);
    else{mov(11,2);small_imm(11,5,1);rr(0x21,2,11);}
    back=near_cond(0x85);patch_near(back,outer);
    if(hw_done)patch_near(hw_done,n);
    if(field_done)patch_near(field_done,n);
    if(signed_done)patch_near(signed_done,n);
    patch_near(identity,n);patch_near(inv_done,n);patch_near(fwd_done,n);
    if(zero_fused)patch_near(zero_fused,n);
    mov(i,bound);
    size_t skip_data=v89_skip();
    uint64_t f=2,b=(UINT64_C(1)<<63)|(V108_RED>>1);
    patch_near(fwd_addr,n);if(window)v111_table(f,window);else for(unsigned j=0;j<64;j++){imm(f,8);f=v108_mul(f,f);}
    patch_near(inv_addr,n);if(signed_inv_addr)patch_near(signed_inv_addr,n);if(window)v111_table(b,window);else for(unsigned j=0;j<64;j++){imm(b,8);b=v108_mul(b,b);}
    if(near_addr){
        if(!v116_gf2_table_at){v116_gf2_table_at=n;v116_gf2_near_table(near_stride,near_radius);table_bytes+=near_bytes;}
        patch_near(near_addr,v116_gf2_table_at);
    }
    if(field_encode){
        if(!v116_field_encode_at){v116_field_tables(field_width);table_bytes+=v116_gf2_near>=14?1088u:2u*(64u/field_width)*(1u<<field_width)*8u;}
        patch_near(field_encode,v116_field_encode_at);patch_near(field_decode,v116_field_decode_at);
    }
    patch_near(skip_data,n);
    v108_loops++;v108_table_bytes+=table_bytes;v108_emitted+=(unsigned)(n-first);
    if(window){v111_tables++;v111_bytes+=table_bytes;}
    return end-start;
}
/* V114 generic homogeneous linear maps on one u64 state. Recognize
 * up to eight sequential literal shifts or XOR-with-shift assignments.
 * Derive a monic annihilator of the entire 64x64 operator by exact
 * Gaussian elimination on vectorized matrix powers, not on one seed.
 * Verify the relation independently on every basis vector. No
 * invertibility or period assumption; singular maps are supported.
 * Forward-only width-4 residues modulo the proven polynomial. */
typedef struct {unsigned right,shift,xor_old;} V114Op;
static uint64_t v114_value(uint64_t x,const V114Op *ops,unsigned count){
    for(unsigned j=0;j<count;j++){
        uint64_t y=ops[j].right?x>>ops[j].shift:x<<ops[j].shift;
        x=ops[j].xor_old?x^y:y;
    }
    return x;
}
static void v114_step(unsigned reg,const V114Op *ops,unsigned count){
    for(unsigned j=0;j<count;j++){
        if(ops[j].xor_old){mov(11,reg);v108_shift(11,ops[j].shift,ops[j].right);rr(0x31,reg,11);}
        else v108_shift(reg,ops[j].shift,ops[j].right);
    }
}
static unsigned v114_relation(const V114Op *ops,unsigned count,uint64_t *red){
    uint64_t basis[64][64],rel[64],power[64],work[64];unsigned piv[64],used=0;
    for(unsigned j=0;j<64;j++)power[j]=UINT64_C(1)<<j;
    for(unsigned degree=0;degree<=64;degree++){
        memcpy(work,power,sizeof(work));
        uint64_t c=degree<64?UINT64_C(1)<<degree:0;
        for(unsigned j=0;j<used;j++){
            unsigned k=piv[j];
            if((work[k/64]>>(k%64))&1){
                for(unsigned b=0;b<64;b++)work[b]^=basis[j][b];
                c^=rel[j];
            }
        }
        unsigned col=0;while(col<64&&!work[col])col++;
        if(col==64){
            if(!degree)return 0;
            if(degree<64)c^=UINT64_C(1)<<degree;
            for(unsigned j=0;j<64;j++){
                uint64_t x=UINT64_C(1)<<j,z=0;
                for(unsigned k=0;k<degree;k++){
                    if((c>>k)&1)z^=x;
                    x=v114_value(x,ops,count);
                }
                if(z!=x)return 0;
            }
            *red=c;return degree;
        }
        if(degree==64)return 0;
        piv[used]=col*64+(unsigned)__builtin_ctzll(work[col]);
        rel[used]=c;memcpy(basis[used],work,sizeof(work));used++;
        for(unsigned j=0;j<64;j++)power[j]=v114_value(power[j],ops,count);
    }
    return 0;
}
static uint64_t v114_mul(uint64_t a,uint64_t b,unsigned degree,uint64_t red){
    uint64_t z=0,mask=degree==64?UINT64_MAX:(UINT64_C(1)<<degree)-1;
    while(b){
        if(b&1)z^=a;
        b>>=1;uint64_t top=a>>(degree-1);a=(a<<1)&mask;if(top)a^=red;
    }
    return z;
}
static void v114_table(unsigned degree,uint64_t red){
    uint64_t p=degree==1?red:2;
    for(unsigned j=0;j<64;j+=4){
        uint64_t q=1;
        for(unsigned d=0;d<16;d++){imm(q,8);q=v114_mul(q,p,degree,red);}
        p=q;
    }
}
static int v114_assignment(size_t *p,size_t end,uint64_t state,V114Op *op){
    size_t j=*p;
    if(!match_ir(&j,end,LOAD,state))return 0;
    unsigned xo=0;
    if(j<end&&ir[j].op==LOAD&&ir[j].arg==state){j++;xo=1;}
    if(j>=end||(ir[j].op!=SHL64&&ir[j].op!=SHR64)||ir[j].arg>63)return 0;
    *op=(V114Op){ir[j].op==SHR64,(unsigned)ir[j].arg,xo};j++;
    if(xo&&!match_ir(&j,end,XOR,U64))return 0;
    if(!match_ir(&j,end,STORE,state))return 0;
    *p=j;return 1;
}
static size_t v114_loop(size_t start){
    if(!v114_general||!v109_active||!v108_enabled||v111_window||v112_pclmul||
       start<prefix||v114_loops>=8||v114_bytes+2048>16384)return 0;
    size_t p=start;uint64_t idx,lim,end64,state;
    if(!read_ir(&p,ni,LOAD,&idx)||!read_ir(&p,ni,LOAD,&lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end>=ni||end<=p||idx==lim||local_types[idx]!=U64||local_types[lim]!=U64||
       (bench_kernel&&timer_end>start&&timer_end<end))return 0;
    if(!read_ir(&p,end,LOAD,&state)||state==idx||state==lim||local_types[state]!=U64)return 0;
    p--;V114Op ops[8];unsigned count=0;
    while(count<8&&v114_assignment(&p,end,state,&ops[count]))count++;
    if(!count||!pair_increment(&p,end,idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    for(size_t j=0;j<ni;j++)if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    uint64_t red=0;unsigned degree=v114_relation(ops,count,&red);if(!degree)return 0;
    unsigned x=locals[state],i=locals[idx],bound=locals[lim];
    rr(0x39,i,bound);jump(0x83,end);
    mov(2,bound);rr(0x29,2,i);
    cmp_imm(2,64);size_t large=near_cond(0x87),loop=n;
    v114_step(x,ops,count);small_imm(2,5,1);
    size_t again=near_cond(0x85);patch_near(again,loop);size_t direct_done=v89_skip();
    patch_near(large,n);
    OP(0x48,0x8d,0x3d);size_t addr=n;imm(0,4);
    size_t outer=n;v111_select_digit(4);
    mov(6,x);OP(0x31,0xc9);
    size_t inner=n;
    mov(11,1);rr(0x31,11,6);OP(0xa8,1);rex(1,11);OP(0x0f,0x45);emit(0xcb);
    OP(0x48,0xd1,0xe8);size_t inner_done=near_cond(0x84);
    v114_step(6,ops,count);size_t next=v89_skip();patch_near(next,inner);
    patch_near(inner_done,n);mov(x,1);rr(0x85,2,2);
    again=near_cond(0x85);patch_near(again,outer);
    patch_near(direct_done,n);mov(i,bound);
    size_t skip=v89_skip();patch_near(addr,n);v114_table(degree,red);patch_near(skip,n);
    v114_loops++;v114_bytes+=2048;v114_proofs+=64;
    if(degree<v114_min_degree)v114_min_degree=degree;
    if(degree>v114_max_degree)v114_max_degree=degree;
    if(v114_stats)fprintf(stderr,"V114_RELATION degree=%u red=%016llx assignments=%u\n",degree,(unsigned long long)red,count);
    return end-start;
}
/* V118: a private, fully initialized affine array, followed immediately
 * by a read-only prefix sum. Proof over verified IR, not fixture names.
 * No materialized storage. Exact u64 wrapping arithmetic; keep both
 * final induction variables, accumulator, and original bounds trap.
 * No externally entered or observable eliminated array region. */
typedef struct {uint64_t init,scale,bias,length;V94Loop reduce;} V118Array;
static int v118_zero_at_prefix(uint64_t id){
    int zero=0;
    for(size_t k=0;k<prefix;k++)if(ir[k].op==STORE&&ir[k].arg==id)
        zero=k>0&&ir[k-1].op==ICON&&ir[k-1].arg==0;
    return zero;
}
static int v118_array_match(size_t start,V118Array *v){
    if((!v118_affine_array&&!v119_xor_array)||!optimize||!virtual_arrays||!compose_arrays||
       !fold_init||!reduce_compose||!direct_regs||narr!=1||nfunc||start!=prefix)return 0;
    size_t p=start;uint64_t end64,a;
    if(!read_ir(&p,ni,LOAD,&v->init)||!read_ir(&p,ni,ICON,&v->length)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end64))return 0;
    size_t end=(size_t)end64;
    if(end<=p||end>=ni||!v->length||v->length!=arrays[0].length)return 0;
    if(!match_ir(&p,end,LOAD,v->init)||!match_ir(&p,end,LOAD,v->init)||
       !read_ir(&p,end,LOAD,&v->scale)||!match_ir(&p,end,MUL,U64)||
       !read_ir(&p,end,LOAD,&v->bias)||!match_ir(&p,end,ADD,U64)||
       !read_ir(&p,end,ASTORE,&a)||a!=0||!pair_increment(&p,end,v->init)||
       !match_ir(&p,end,JMP,start)||p!=end)return 0;
    V94Loop *w=&v->reduce;
    if(!v94_match(end,w)||w->count!=1||w->array[0]!=0||
       !((w->op[0]==ADD&&v118_affine_array)||(w->op[0]==XOR&&v119_xor_array))||
       w->bound.op!=LOAD)return 0;
    uint64_t vars[]={v->init,v->scale,v->bias,w->idx,w->total[0],w->bound.arg};
    unsigned seen=0;
    for(unsigned k=0;k<6;k++){
        if(vars[k]>=nv||local_types[vars[k]]!=U64||(seen&(1u<<vars[k])))return 0;
        seen|=1u<<vars[k];
    }
    if(!v118_zero_at_prefix(v->init)||!v118_zero_at_prefix(w->idx))return 0;
    if(bench_kernel&&(ni<4||w->end>ni-4))return 0;
    for(size_t k=0;k<ni;k++){
        Ins x=ir[k];
        if(k<start||k>=w->end){
            if(x.op==ALOAD||x.op==ASTORE)return 0;
            if((x.op==JMP||x.op==JZ)&&x.arg<w->end)return 0;
            if(k<start&&(x.op==JMP||x.op==JZ))return 0;
        }
    }
    return 1;
}
static size_t v118_array_emit(size_t start){
    V118Array v;
    if(!virtual_main||!v118_array_match(start,&v))return 0;
    unsigned nb=locals[v.reduce.bound.arg],sum=locals[v.reduce.total[0]];
    cmp_imm(nb,v.length);size_t valid=near_cond(0x86);
    constant(0,60);constant(7,76);OP(0x0f,0x05);patch_near(valid,n);
    if(v.reduce.op[0]==XOR){
        /* Stream the affine progression in registers. No array loads or
         * stores; unsigned addition is exactly modulo 2^64. */
        if(v119_xor_sse2){
            /* Six distinct u64 locals are proven by the matcher. The
             * producer index is dead until its final length assignment.
             * Reuse the existing SSE2 emitter: tr is temporary, sr is
             * the original accumulator; RAX/RCX/RDX/RSI/R11 and XMM0..4
             * are scratch, disjoint from the local bank. No CPUID needed. */
            mov(0,locals[v.bias]);mov(1,locals[v.scale]);mov(2,nb);
            rr(0x85,2,2);size_t empty=near_cond(0x84);
            pair_vector_consume(locals[v.init],sum);
            patch_near(empty,n);v119_xor_sse2_sites++;
        }else{
            mov(0,locals[v.bias]);mov(1,nb);
            rr(0x85,1,1);size_t empty=near_cond(0x84);
            size_t loop=n;rr(0x31,sum,0);rr(0x01,0,locals[v.scale]);
            small_imm(1,5,1);size_t again=near_cond(0x85);patch_near(again,loop);
            patch_near(empty,n);
        }
        constant(locals[v.init],v.length);
        mov(locals[v.reduce.idx],nb);v119_xor_sites++;
        return v.reduce.end-start;
    }
    /* n(n-1)/2 = (n>>1)*((n-1)|1) for all u64 n, including zero.
     * Divide before multiplying so modular overflow cannot lose a bit. */
    mov(0,nb);v108_shift(0,1,1);mov(1,nb);
    small_imm(1,5,1);small_imm(1,1,1);multiply_reg(0,1);
    multiply_reg(0,locals[v.scale]);mov(1,nb);
    multiply_reg(1,locals[v.bias]);rr(0x01,0,1);rr(0x01,sum,0);
    constant(locals[v.init],v.length);mov(locals[v.reduce.idx],nb);
    v118_affine_sites++;
    return v.reduce.end-start;
}
/* R03: private square producer followed by ADD and XOR reductions.
 * Match verified IR only; no workload names, learned parameters or
 * input-specific answers. Both reductions must start at zero, have
 * identical runtime bounds and unit increments. No array escapes. */
typedef struct {uint64_t idx,x,y,len,bound,total,xor_total;size_t end;unsigned different;} V120Dual;
static int v120_dual_match(size_t start,V120Dual *v){
    if(!v120_dual||!optimize||!virtual_arrays||!compose_arrays||!fold_init||
       !reduce_compose||!direct_regs||!vectorize||nfunc||narr<1||narr>2||start!=prefix)return 0;
    size_t p=start;uint64_t end,a;
    if(!read_ir(&p,ni,LOAD,&v->idx)||!read_ir(&p,ni,ICON,&v->len)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end)||
       end<=p||end>=ni||!v->len||v->len!=arrays[0].length)return 0;
    if(!match_ir(&p,end,LOAD,v->idx)||!match_ir(&p,end,LOAD,v->idx)||
       !match_ir(&p,end,LOAD,v->idx)||!match_ir(&p,end,MUL,U64)||
       !read_ir(&p,end,LOAD,&v->x)||!match_ir(&p,end,XOR,U64)||
       !read_ir(&p,end,LOAD,&v->y)||!match_ir(&p,end,ADD,U64)||
       !read_ir(&p,end,ASTORE,&a)||a!=0)return 0;
    v->different=narr==2;
    if(v->different){
        if(arrays[1].length!=v->len||
           !match_ir(&p,end,LOAD,v->idx)||!match_ir(&p,end,LOAD,v->idx)||
           !match_ir(&p,end,LOAD,v->idx)||!match_ir(&p,end,MUL,U64)||
           !match_ir(&p,end,LOAD,v->y)||!match_ir(&p,end,XOR,U64)||
           !match_ir(&p,end,LOAD,v->x)||!match_ir(&p,end,ADD,U64)||
           !match_ir(&p,end,ASTORE,1))return 0;
    }
    if(!pair_increment(&p,end,v->idx)||!match_ir(&p,end,JMP,start)||p!=end)return 0;
    p=(size_t)end;
    if(!match_ir(&p,ni,ICON,0)||!match_ir(&p,ni,STORE,v->idx))return 0;
    V94Loop r,s;
    if(!v94_match(p,&r)||r.idx!=v->idx||r.bound.op!=LOAD||
       r.array[0]!=0||r.op[0]!=ADD)return 0;
    v->bound=r.bound.arg;v->total=r.total[0];
    if(r.count==2){
        if(r.array[1]!=v->different||r.op[1]!=XOR)return 0;
        v->xor_total=r.total[1];v->end=r.end;
    }else{
        p=r.end;
        if(!match_ir(&p,ni,ICON,0)||!match_ir(&p,ni,STORE,v->idx)||
           !v94_match(p,&s)||s.count!=1||s.idx!=v->idx||
           s.bound.op!=LOAD||s.bound.arg!=v->bound||
           s.array[0]!=v->different||s.op[0]!=XOR)return 0;
        v->xor_total=s.total[0];v->end=s.end;
    }
    uint64_t vars[]={v->idx,v->x,v->y,v->bound,v->total,v->xor_total};
    unsigned seen=0;
    for(unsigned k=0;k<6;k++){
        if(vars[k]>=nv||local_types[vars[k]]!=U64||(seen&(1u<<vars[k])))return 0;
        seen|=1u<<vars[k];
    }
    if(!v118_zero_at_prefix(v->idx))return 0;
    if(bench_kernel&&(ni<4||v->end>ni-4))return 0;
    for(size_t k=0;k<ni;k++){
        Ins z=ir[k];
        if(k<start||k>=v->end){
            if(z.op==ALOAD||z.op==ASTORE)return 0;
            if((z.op==JMP||z.op==JZ)&&(k<start||z.arg<v->end))return 0;
        }
    }
    return 1;
}
static size_t v120_dual_emit(size_t start){
    V120Dual v;
    if(!virtual_main||!v120_dual_match(start,&v))return 0;
    unsigned nb=locals[v.bound],x=locals[v.x],y=locals[v.y];
    unsigned t=locals[v.total],u=locals[v.xor_total],idx=locals[v.idx];
    cmp_imm(nb,v.len);size_t valid=near_cond(0x86);
    constant(0,60);constant(7,76);OP(0x0f,0x05);patch_near(valid,n);
    /* SSE2 lanes i=0,1: q=i*i, d=4*i+4. Each pair advances
     * q+=d, d+=8. XMM0..7 and RAX/RCX/RDX/RSI are scratch.
     * No source local is clobbered except its final accumulator/index. */
    mov(2,nb);mov(11,nb);small_imm(11,4,1);v108_shift(2,1,1);
    constant(0,0);constant(1,1);
    rr(0x85,2,2);size_t no_pairs=near_cond(0x84);
    xmm_from_gpr(0,0);xmm_from_gpr(1,1);xmm_rr(0x6c,0,1);
    constant(6,4);xmm_from_gpr(1,6);constant(6,8);xmm_from_gpr(2,6);
    xmm_rr(0x6c,1,2);xmm_splat(2,6);
    xmm_rr(0xef,3,3);xmm_rr(0xef,4,4);
    xmm_splat(5,x);xmm_splat(6,y);
    size_t loop=n;
    xmm_copy(7,0);xmm_rr(0xef,7,5);xmm_rr(0xd4,7,6);
    xmm_rr(0xd4,3,7);
    if(v.different){xmm_copy(7,0);xmm_rr(0xef,7,6);xmm_rr(0xd4,7,5);}
    xmm_rr(0xef,4,7);xmm_rr(0xd4,0,1);xmm_rr(0xd4,1,2);
    small_imm(2,5,1);size_t repeat=near_cond(0x85);patch_near(repeat,loop);
    gpr_from_xmm(0,0);
    xmm_copy(7,3);OP(0x66,0x0f,0x73,0xdf,0x08);
    xmm_rr(0xd4,3,7);gpr_from_xmm(6,3);rr(0x01,t,6);
    xmm_copy(7,4);OP(0x66,0x0f,0x73,0xdf,0x08);
    xmm_rr(0xef,4,7);gpr_from_xmm(6,4);rr(0x31,u,6);
    patch_near(no_pairs,n);
    rr(0x85,11,11);size_t done=near_cond(0x84);
    mov(6,0);rr(0x31,6,x);rr(0x01,6,y);rr(0x01,t,6);
    if(v.different){mov(6,0);rr(0x31,6,y);rr(0x01,6,x);}
    rr(0x31,u,6);patch_near(done,n);
    mov(idx,nb);v120_dual_sites++;
    return v.end-start;
}
/* R04: sole private store, then invariant-cell reduction. Runtime
 * read/write keys may alias; all other cells have initial value zero.
 * Preserve the unconditional store trap before the zero-trip test. */
typedef struct {uint64_t wk,rk,value,idx,lim,total;size_t end;enum Op op;} V121Cell;
static int v121_cell_match(size_t start,V121Cell *v){
    if(!v121_cell||!optimize||!virtual_arrays||!direct_regs||
       !compose_arrays||!fold_init||!reduce_compose||!compact_mem||
       !invariant_cell||!hoist_invariants||narr!=1||nfunc||start!=prefix)return 0;
    size_t p=start;uint64_t a,end;
    if(!read_ir(&p,ni,LOAD,&v->wk)||!read_ir(&p,ni,LOAD,&v->value)||
       !match_ir(&p,ni,ASTORE,0))return 0;
    size_t loop=p;
    if(!read_ir(&p,ni,LOAD,&v->idx)||!read_ir(&p,ni,LOAD,&v->lim)||
       !match_ir(&p,ni,LT,0)||!read_ir(&p,ni,JZ,&end)||
       end<=p||end>=ni||!read_ir(&p,end,LOAD,&v->total)||
       !read_ir(&p,end,LOAD,&v->rk)||!read_ir(&p,end,ALOAD,&a)||a!=0||p>=end)return 0;
    Ins op=ir[p++];
    if(op.arg!=U64||(op.op!=ADD&&op.op!=SUB&&op.op!=XOR&&op.op!=MUL)||
       !match_ir(&p,end,STORE,v->total)||!pair_increment(&p,end,v->idx)||
       !match_ir(&p,end,JMP,loop)||p!=end)return 0;
    v->op=op.op;v->end=(size_t)end;
    uint64_t vars[]={v->wk,v->rk,v->value,v->idx,v->lim,v->total};
    for(unsigned k=0;k<6;k++)if(vars[k]>=nv||local_types[vars[k]]!=U64)return 0;
    if(v->idx==v->lim||v->idx==v->total||v->lim==v->total||
       v->idx==v->wk||v->idx==v->rk||v->idx==v->value||
       v->total==v->wk||v->total==v->rk||v->total==v->value)return 0;
    if(bench_kernel&&(ni<4||v->end>ni-4))return 0;
    for(size_t k=0;k<ni;k++){
        Ins z=ir[k];
        if(k<start||k>=v->end){
            if(z.op==ALOAD||z.op==ASTORE)return 0;
            if((z.op==JMP||z.op==JZ)&&(k<start||z.arg<v->end))return 0;
        }
    }
    return 1;
}
static size_t v121_cell_emit(size_t start){
    V121Cell v;
    if(!virtual_main||!v121_cell_match(start,&v))return 0;
    unsigned wk=locals[v.wk],rk=locals[v.rk],ic=locals[v.idx];
    unsigned nb=locals[v.lim],tr=locals[v.total];
    array_guard(wk,0);
    rr(0x39,ic,nb);size_t empty=near_cond(0x83);
    if(v.wk!=v.rk){
        array_guard(rk,0);
        constant(11,0);rr(0x39,wk,rk);size_t unequal=near_cond(0x85);
        mov(11,locals[v.value]);patch_near(unequal,n);
    }else mov(11,locals[v.value]);
    mov(2,nb);rr(0x29,2,ic);mov(ic,nb);
    if(v.op==ADD||v.op==SUB){
        multiply_reg(11,2);rr(v.op==ADD?0x01:0x29,tr,11);
    }else if(v.op==XOR){
        OP(0xf6,0xc2,0x01);size_t even=near_cond(0x84);
        rr(0x31,tr,11);patch_near(even,n);
    }else{
        size_t power=n;
        OP(0xf6,0xc2,0x01);size_t skip=near_cond(0x84);
        multiply_reg(tr,11);patch_near(skip,n);
        OP(0x48,0xd1,0xea);size_t done=near_cond(0x84);
        multiply_reg(11,11);size_t again=v89_skip();patch_near(again,power);patch_near(done,n);
    }
    patch_near(empty,n);v121_cell_sites++;return v.end-start;
}
/* V127 local SSA value identity: t <- t XOR E, repeated adjacent
 * with the identical total, pure u64 expression E independent of t.
 * Any even count is identity, any odd count is a single assignment.
 * No load from arrays, calls, division, control effects or mutations
 * of E's input variables are permitted. Reject interior entry and
 * timer boundaries; the last STORE is the only possible live change.
 * Bounded expression depth and run length; no global dataflow rewrite. */
static size_t v127_parity_match(size_t start,size_t *expr_end,size_t *repeats){
    if(!v127_ssa_parity||!optimize||!direct_regs||start<prefix||
       start>=ni||ir[start].op!=LOAD)return 0;
    unsigned dst=(unsigned)ir[start].arg;
    if(local_types[dst]!=U64)return 0;
    size_t p=start+1,d=0,ops=0;
    for(;p<ni&&p-start<=64;p++){
        Ins x=ir[p];
        if(d==1&&x.op==XOR&&x.arg==U64&&p+1<ni&&ir[p+1].op==STORE&&ir[p+1].arg==dst)break;
        if(x.op==LOAD||x.op==ICON){
            if(d==5||(x.op==LOAD&&(x.arg==dst||local_types[x.arg]!=U64)))return 0;
            d++;
        }else if(direct_binary(x)&&x.arg==U64&&d>=2){d--;ops++;}
        else return 0;
    }
    if(p>=ni||p-start>64||d!=1||!ops)return 0;
    size_t width=p+2-start,end=start+width,count=1;
    while(count<1024&&end+width<=ni){
        size_t j=0;for(;j<width;j++)if(ir[start+j].op!=ir[end+j].op||ir[start+j].arg!=ir[end+j].arg)break;
        if(j!=width)break;
        end+=width;count++;
    }
    if(count<2||(bench_kernel&&timer_end>start&&timer_end<end))return 0;
    for(size_t j=0;j<ni;j++)if((ir[j].op==JZ||ir[j].op==JMP)&&ir[j].arg>start&&ir[j].arg<end)return 0;
    *expr_end=p;*repeats=count;return end-start;
}
static size_t v127_parity_emit(size_t start){
    size_t p,count,width=v127_parity_match(start,&p,&count);
    if(!width)return 0;
    unsigned dst=(unsigned)ir[start].arg;
    if(count&1){
        size_t d=0;
        for(size_t j=start+1;j<p;j++){
            Ins x=ir[j];
            if(x.op==LOAD)mov(scratch[d++],locals[x.arg]);
            else if(x.op==ICON)constant(scratch[d++],x.arg);
            else{pure_reg(x,scratch[d-2],scratch[d-1]);d--;}
        }
        rr(0x31,locals[dst],scratch[0]);
    }
    v127_ssa_sites++;v127_ssa_removed+=(unsigned)(count-(count&1));
    return width;
}
/* Bypass automatic SSA only for the completely matched pure straight-line
 * program. Never override explicit SSA selection or other source effects.
 * Prefix and final output keep the established register backend. */
static int v127_preflight(void){
    if(!v127_ssa_parity||!optimize||!direct_regs||narr||nfunc||ssa_native||!prefix||ni<prefix+4)return 0;
    if(ir[ni-2].op!=ICON||ir[ni-1].op!=EXIT)return 0;
    plan_timer();size_t expr_end,count;
    size_t width=v127_parity_match(prefix,&expr_end,&count);
    if(!width)return 0;
    size_t end=prefix+width;
    if(end+2>ni-2||ir[end].op!=LOAD||ir[end].arg!=ir[prefix].arg)return 0;
    /* Ordinary code can expose other locals after the matched body.
     * The timed verifier still enforces exactly one output. */
    for(size_t j=end;j<ni-2;j+=2)
        if(j+1>=ni-2||ir[j].op!=LOAD||ir[j+1].op!=WRITE)return 0;
    return (ni-2-end)%2==0;
}
static void generate_body(int function){
    if(!ni||ni>IMAX||!firin_legacy_begin(&legacy,ni))fail("legacy workspace allocation failed");
    if(offsets||fixes||fix_capacity)fail("branch workspace custody");
    offsets=firin_offsets_new(ni);if(!offsets)fail("offset allocation failed");
    size_t d=0;nf=0;memset(legacy.mod_bound,0,legacy.count*sizeof(*legacy.mod_bound));
    if(!function){prove_bounds();prove_array_indices();}
    plan_dead_stores();plan_constants();plan_hoist(function);plan_cse(function);plan_fusion();matrix_emitted=0;
    emit_pool();
    for(size_t i=0;i<ni;i++){Ins x=ir[i];
        if(!function&&bench_kernel&&i==prefix)timer_stamp(0);
        if(hoist_active&&i==prefix)emit_hoist();
        offsets[i]=n;pos=x.span;unsigned r,l;
        if(!function&&bench_kernel&&i==timer_end)timer_stamp(1);
        if(!function&&d==0){size_t count=v121_cell_emit(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v120_dual_emit(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v118_array_emit(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v108_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v114_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v127_parity_emit(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=polynomial_block(i);if(count){i+=count-1;continue;}}
        if(d==0&&legacy.dead_span[i]){i+=legacy.dead_span[i]-1;continue;}
        /* Only verified adjacent READ/STORE or LOAD/WRITE, empty stack.
         * Keep timer boundaries and all existing constant plans intact. */
        if(!function&&optimize&&io_fast&&!bench_kernel&&d==0&&i+1<ni){
            Ins y=ir[i+1];
            if(x.op==READ&&y.op==STORE&&local_types[y.arg]==U64&&!legacy.dead_span[i+1]){
                syscall_io(0,0);stackmem(0x8b,locals[y.arg],520);i++;continue;
            }
            if(x.op==LOAD&&y.op==WRITE&&!legacy.const_span[i]){
                stackmem(0x89,locals[x.arg],520);syscall_io(1,0);i++;continue;
            }
        }
        /* Peepholes on verified straight-line sequences only. Interior IR
         * indices have nonempty stacks, so the verifier forbids jumps there. */
        if(!function&&optimize&&i+1<ni&&ir[i+1].op==ALOAD&&(x.op==LOAD||x.op==ICON)){
            size_t a=ir[i+1].arg;
            if(x.op==ICON&&x.arg<arrays[a].length){
                stackmem(0x8b,11,arrays[a].offset+x.arg*8);put(d++,11);i++;continue;
            }
            if(x.op==LOAD){unsigned index=locals[x.arg];if(!legacy.proven_index[i+1])array_guard(index,a);
                arraymem(0x8b,11,index,a);put(d++,11);i++;continue;}
        }
        if(!function&&optimize&&compose_arrays&&d==0){size_t count=fold_initial_loop(i);if(count){i+=count-1;continue;}count=compose_loop(i,NULL);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v94_fused_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&simd_v93&&d==0){size_t count=dynamic_reduce_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&optimize&&vectorize&&d==0){size_t count=vector_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v124_constant_cycle(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=runtime_remainder_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=small_state_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=dynamic_reduce_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=invariant_cell_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=invariant_hash_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=dependency_recurrence(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=repeated_progression_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=rotate_recurrence_loop(i);if(count){i+=count-1;continue;}}
        if(d==0){size_t count=pair_progression_loop(i,function);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=v102_phase_loop(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=symbolic_affine_power(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=matrix_time_jump(i);if(count){i+=count-1;continue;}}
        if(optimize&&d==0){size_t count=affine_loop(i);if(count){i+=count-1;continue;}}
        if(optimize && d==0 && diamond(i)){i+=12;continue;}
        if(!function&&d==0){size_t count=affine_fusion_expr(i);if(count){d=1;i+=count-1;continue;}}
        if(d==0){size_t count=schedule_pair(i);if(count){i+=count-1;continue;}}
        if(d==0){size_t count=register_assignment_chain(i);if(count){i+=count-1;continue;}}
        if(!function&&d==0){size_t count=array_read_chain(i);if(count){i+=count-1;continue;}}
        if(d==0&&legacy.cse_first[i])emit_cse(legacy.cse_first[i]-1);
        if(legacy.cse_at[i]){
            if(d>0&&i+3<ni&&direct_binary(ir[i+3])){
                direct_rhs(d-1,cse_reg,ir[i+3]);i+=3;continue;
            }
            put(d++,cse_reg);i+=2;continue;
        }
        if(hoist_active&&legacy.hoist_at[i]){
            if(d>0&&i+3<ni&&direct_binary(ir[i+3])){
                direct_rhs(d-1,hoist_reg,ir[i+3]);i+=3;continue;
            }
            put(d++,hoist_reg);i+=2;continue;
        }
        if(optimize&&strength_reduce&&d>0){
            size_t span=legacy.const_span[i]?legacy.const_span[i]:x.op==ICON?1:0;
            uint64_t v=legacy.const_span[i]?legacy.const_value[i]:x.arg;
            if(span&&i+span<ni&&direct_binary(ir[i+span])){
                /* Avoid emitting even a spill reload unless the immediate
                 * is representable by a supported operation. */
                Ins op=ir[i+span];
                int allowed=short_imm(v)||(op.op==MUL&&v&&!(v&(v-1)));
                if(op.op==MUL&&eq_v98&&d<=5&&v98_multiply(scratch[d-1],v)){
                    i+=span;continue;
                }
                if(allowed){
                    unsigned reg=get(d-1,11);
                    if(!(op.op==MUL&&d<=5&&(policy_multiply(reg,v)||super_two_register(reg,v)||super_parallel_multiply(reg,v)))&&
                       !strength_imm(reg,op,v))fail("internal strength selection");
                    put(d-1,reg);i+=span;continue;
                }
            }
        }
        if(legacy.const_span[i]){
            /* A verified expression subtree has no interior branch target. */
            if(d<5)literal_to(scratch[d],legacy.const_value[i]);else{literal_to(11,legacy.const_value[i]);put(d,11);}
            d++;i+=legacy.const_span[i]-1;continue;
        }
        if(optimize && d==0 && i+3<ni && x.op==LOAD && ir[i+1].op==ICON && ir[i+1].arg<=INT32_MAX && ir[i+3].op==STORE && ir[i+3].arg==x.arg){
            enum Op op=ir[i+2].op;
            if(ir[i+2].arg==U64&&(op==ADD||op==SUB||op==XOR)){unsigned reg=locals[x.arg],ext=op==ADD?0:op==SUB?5:6;rex(0,reg);emit(0x81);emit(0xc0|(ext<<3)|(reg&7));imm(ir[i+1].arg,4);i+=3;continue;}
        }
        if(optimize && d==0 && i+3<ni && x.op==LOAD && (ir[i+1].op==LOAD||(ir[i+1].op==ICON&&ir[i+1].arg<=INT32_MAX)) && ir[i+3].op==JZ){
            enum Op op=ir[i+2].op;
            if(op==LT||op==EQ||op==NE){unsigned reg=locals[x.arg];if(ir[i+1].op==LOAD)rr(0x39,reg,locals[ir[i+1].arg]);else{rex(0,reg);emit(0x81);emit(0xf8|(reg&7));imm(ir[i+1].arg,4);}jump(op==LT?0x83:op==EQ?0x85:0x84,ir[i+3].arg);i+=3;continue;}
        }
        if(optimize&&direct_regs&&d==0&&i+3<ni&&x.op==LOAD&&ir[i+1].op==LOAD&&
           direct_binary(ir[i+2])&&ir[i+3].op==STORE){
            direct_assignment(locals[ir[i+3].arg],locals[x.arg],locals[ir[i+1].arg],ir[i+2]);
            i+=3;continue;
        }
        if(optimize&&direct_regs&&d>0&&x.op==LOAD&&i+1<ni&&direct_binary(ir[i+1])){
            direct_rhs(d-1,locals[x.arg],ir[i+1]);i++;continue;
        }
        if(optimize && d>0 && x.op==ICON && i+1<ni){
            enum Op op=ir[i+1].op;
            if(op==MOD&&ir[i+1].arg==U64){if(!legacy.mod_bound[i]||!bounded_remainder(d-1,x.arg,legacy.mod_bound[i]-1))remainder_constant(d-1,x.arg);i++;continue;}
            if(ir[i+1].arg==U64&&x.arg<=INT32_MAX&&(op==ADD||op==SUB||op==XOR||op==MUL)){
                unsigned reg=get(d-1,11);
                if(op==MUL){rex(reg,reg);emit(0x69);emit(0xc0|((reg&7)<<3)|(reg&7));}
                else{unsigned ext=op==ADD?0:op==SUB?5:6;rex(0,reg);emit(0x81);emit(0xc0|(ext<<3)|(reg&7));}
                imm(x.arg,4);put(d-1,reg);i++;continue;
            }
        }
        if(optimize&&x.op==ICON&&i+1<ni&&ir[i+1].op==CAST){
            enum Type t=(enum Type)ir[i+1].arg;uint64_t value=x.arg;
            if(t==U8)value&=255;else if(t==U16)value&=65535;else if(t==U32)value&=UINT32_MAX;
            if(d<5)constant(scratch[d],value);else{constant(11,value);put(d,11);}d++;i++;continue;
        }
        switch(x.op){
        case BCON:case ICON:if(d<5)literal_to(scratch[d],x.arg);else{literal_to(11,x.arg);put(d,11);}d++;break;
        case CALL:d-=funcs[x.arg].argc;emit_call(x.arg,d);d++;break;
        case SHL64:case SHR64:r=get(d-1,11);v108_shift(r,(unsigned)x.arg,x.op==SHR64);put(d-1,r);break;
        case CAST:if(narrow_type((enum Type)x.arg)){r=get(d-1,11);normalize(r,(enum Type)x.arg);put(d-1,r);}break;
        case ALOAD:mov(11,get(d-1,11));if(!legacy.proven_index[i])array_guard(11,x.arg);arraymem(0x8b,11,11,x.arg);put(d-1,11);break;
        case ASTORE:if(!legacy.proven_index[i])array_guard(0,x.arg);arraymem(0x89,1,0,x.arg);d=0;break;
        case MOD:d-=2;emit_remainder(d);d++;break;
        case LOAD:put(d++,locals[x.arg]);break;
        case STORE:mov(locals[x.arg],get(--d,11));break;
        case ADD:case SUB:case XOR:case MUL:case LT:case EQ:case NE:
            r=get(--d,11);int spilled=d-1>=5;
            if(spilled){stackmem(0x89,0,472);l=get(d-1,0);}else l=scratch[d-1];
            if(x.op<LT&&narrow_type((enum Type)x.arg)){
                /* 32-bit integer instructions zero-extend the result.
                 * For u8/u16 truncate the low bits once afterward. */
                if(x.op==MUL){if(l>=8||r>=8)emit(0x40|((l>>3)<<2)|(r>>3));OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}
                else {if(l>=8||r>=8)emit(0x40|((r>>3)<<2)|(l>>3));emit(x.op==ADD?0x01:x.op==SUB?0x29:0x31);emit(0xc0|((r&7)<<3)|(l&7));}
                if(x.arg!=U32)normalize(l,(enum Type)x.arg);
            }else if(x.op==MUL){rex(l,r);OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}
            else if(x.op==ADD||x.op==SUB||x.op==XOR)rr(x.op==ADD?0x01:x.op==SUB?0x29:0x31,l,r);
            else {rr(0x39,l,r);emit(0x40|(l>>3));OP(0x0f);emit(x.op==LT?0x92:x.op==EQ?0x94:0x95);emit(0xc0|(l&7));rex(l,l);OP(0x0f,0xb6);emit(0xc0|((l&7)<<3)|(l&7));}
            if(spilled){put(d-1,l);stackmem(0x8b,0,472);}
            break;
        case JZ:r=get(--d,11);rr(0x85,r,r);jump(0x84,x.arg);break;
        case JMP:jump(0,x.arg);break;
        case READ:syscall_io(0,d);stackmem(0x8b,11,520);put(d++,11);break;
        case WRITE:r=get(--d,11);stackmem(0x89,r,520);syscall_io(1,d);
            if(!function&&bench_kernel){stackmem(0x8b,0,timer_base+16);stackmem(0x89,0,520);syscall_io(1,0);}break;
        case EXIT:mov(7,get(--d,11));constant(0,60);OP(0x0f,0x05);break;
        case END_BODY:OP(0x0f,0x0b);break; /* unreachable defensive trap */
        case RET:mov(0,get(--d,11));return_rax();break;
        }
    }
    offsets[ni]=n;
    for(size_t i=0;i<nf;i++){
        size_t dest;
        if(!firin_offset_get(offsets,ni,fixes[i].target,n,&dest))fail("unmapped branch fixup target");
        patch_near(fixes[i].at,dest);
    }
    free(offsets);offsets=NULL;free(fixes);fixes=NULL;nf=fix_capacity=0;
    firin_legacy_end(&legacy);
}
/* Direct-call closure after IR inlining. Include all syntactic CALLs
 * (even unreachable ones), so no emitted call can target omitted code. */
static unsigned *used;
/* Post-parse analysis ownership is independent of the growable parser
 * registry. A zero-function module needs no logical function slots, but
 * reserves one sentinel slot to preserve zero-length library operations. */
static void function_analysis_begin(void){
    size_t count=nfunc?nfunc:1;
    FirinWorkspaceSlot slots[]={{count,sizeof(*templates),NULL},
        {count,sizeof(*v97_summary),NULL},{count,sizeof(*used),NULL}};
    if(!firin_group_allocate(slots,sizeof(slots)/sizeof(*slots)))
        fail("function analysis allocation failed");
    templates=slots[0].data;v97_summary=slots[1].data;used=slots[2].data;
}
static void function_analysis_end(void){
    free(templates);templates=NULL;free(v97_summary);v97_summary=NULL;
    free(used);used=NULL;
    free(funcs);funcs=NULL;nfunc=function_capacity=0;
}
static void mark_calls(const Ins *body,size_t count){
    for(size_t i=0;i<count;i++)if(body[i].op==CALL){
        size_t f=body[i].arg;if(!used[f]){used[f]=1;mark_calls(funcs[f].body,funcs[f].count);}
    }
}
/* A deliberately strict whole-main proof. All array uses must lie
 * inside the verified fused region; no physical address may escape.
 * In particular, an array read in a declaration or a later trapping
 * store prevents virtualization. No change to the source verifier. */
static void plan_virtual_array(void){
    if(!optimize||!virtual_arrays)return;
    V121Cell cell;
    if(v121_cell_match(prefix,&cell)){virtual_main=1;return;}
    V120Dual dual;
    if(v120_dual_match(prefix,&dual)){virtual_main=1;return;}
    if(narr!=1)return;
    V118Array affine;
    if(v118_array_match(prefix,&affine)){virtual_main=1;return;}
    plan_only=1;size_t count=fold_initial_loop(prefix);plan_only=0;
    if(!count||planned_array!=0||planned_end!=prefix+count)return;
    for(size_t k=0;k<ni;k++){
        if(k>=prefix&&k<planned_end)continue;
        if(ir[k].op==ALOAD||ir[k].op==ASTORE)return;
    }
    virtual_main=1;
}
/* V64 first physical backend: verified, single straight-line main, u64
 * only, no calls, arrays, branches, traps or narrow types. Source LOAD and
 * STORE alias existing SSA values (no copies). Share V63 allocator; inputs
 * and results occupy closed intervals so a destination cannot clobber an
 * operand at its use. Linux syscall preserves r8/r9/r12/r13/r14; scratch
 * rax/rcx never holds a live allocated value. Unique stack spill slots
 * follow the existing I/O frame. No changed error or timed output ABI.
 * Opt-in until benchmark acceptance; unsupported shapes use legacy. */
typedef struct {unsigned result,lhs,rhs;} NativeSSA;
static size_t native_capacity;
static NativeSSA *native_ssa;
static enum Op *native_ops;
static uint64_t *native_imms;
/* Array identities are disjoint, addresses are exact SSA values.
 * Equal literal indices also alias; unequal literals never alias.
 * Unknown same-array stores kill every potentially overlapping fact.
 * A cached cell comes only from a preceding successful checked access.
 * No memory operation is moved across any other effect. */
enum { MEM_FACTS=32 };
typedef struct {unsigned index,value;} MemFact;
static MemFact (*mem_fact)[MEM_FACTS];
static unsigned char *native_known;
static uint64_t *native_literal;
static unsigned mem_removed,mem_stores,mem_loads;
/* V82: two-key private array symbolic memory. Each exact SSA key
 * has a last written value and timestamp. If the other key's store
 * is newer, a load selects its value iff the runtime keys alias.
 * All other cells remain implicit zero. No array backing is needed.
 * Guard the first access to each key at its original effect position;
 * repeated exact-key accesses cannot subsequently fail. A third key
 * rejects the entire speculative plan before code emission. */
typedef struct {unsigned key,value,stamp,checked,cached;} VirtualKey;
typedef struct {unsigned index,other,guard,select;} VirtualAccess;
static VirtualKey (*virtual_keys)[2];
static VirtualAccess *virtual_access;
static int virtual_try,virtual_active;
static unsigned virtual_loads,virtual_stores,virtual_guards,virtual_selects,virtual_forwarded,virtual_stable_skips;
/* Direct-mapped, bounded, exact value numbering. Hash collisions only
 * lose optimization opportunities: always compare the complete key.
 * SSA IDs are immutable snapshots, including forwarded array values.
 * Reuse arithmetic only, not I/O or checked array loads.
 * A separate reverse-use pass prunes unneeded total definitions. */
enum { REUSE_CACHE=1024 };
typedef struct {enum Op op;unsigned l,r,id;} ReuseFact;
static ReuseFact reuse_cache[REUSE_CACHE];
static unsigned *reuse_def;
static unsigned char *reuse_live;
static unsigned reuse_hits,reuse_cancel,reuse_dead,identity_factor,identity_square,identity_cross;
static unsigned reuse_key(enum Op op,unsigned *l,unsigned *r){
    if(op!=SUB&&*l>*r){unsigned t=*l;*l=*r;*r=t;}
    return (unsigned)((*l*UINT32_C(0x9e3779b1)^*r*UINT32_C(0x85ebca6b)^(unsigned)op*UINT32_C(0xc2b2ae35))&(REUSE_CACHE-1));
}
static unsigned reuse_lookup(enum Op op,unsigned l,unsigned r){
    unsigned k=reuse_key(op,&l,&r);ReuseFact f=reuse_cache[k];
    return f.id&&f.op==op&&f.l==l&&f.r==r?f.id:0;
}
static void reuse_record(enum Op op,unsigned l,unsigned r,unsigned id){
    unsigned k=reuse_key(op,&l,&r);reuse_cache[k]=(ReuseFact){op,l,r,id};
}
/* (a XOR b) XOR b == a and (a+b)-b == a. These are total
 * identities modulo 2^64; actual SSA IDs must match, not names.
 * Never cancel a definition from before the current timing region. */
static unsigned reuse_inverse(enum Op op,unsigned l,unsigned r,size_t region){
    unsigned at=reuse_def[l];
    if(at>=region&&native_ssa[at].result==l){
        NativeSSA v=native_ssa[at];
        if((op==XOR&&ir[at].op==XOR)||(op==SUB&&ir[at].op==ADD)){
            if(v.rhs==r)return v.lhs;
            if(v.lhs==r)return v.rhs;
        }
    }
    if(op==XOR){
        at=reuse_def[r];
        if(at>=region&&native_ssa[at].result==r&&ir[at].op==XOR){
            NativeSSA v=native_ssa[at];if(v.lhs==l)return v.rhs;if(v.rhs==l)return v.lhs;
        }
    }
    return 0;
}
/* V77: exact local algebraic rewriting in Z/(2^64).
 * Reuse existing definition slots, never insert or move an effect.
 * Products must have exactly one SSA use (the matched root).
 * Operand definitions must precede their new uses, and all replaced
 * definitions must belong to the same effect/timing region.
 * Original IR remains unchanged for fallback. */
static unsigned *identity_uses;
static void identity_replace(size_t at,enum Op op,unsigned l,unsigned r,uint64_t immval){
    NativeSSA *v=&native_ssa[at];
    if(v->lhs)identity_uses[v->lhs]--;
    if(v->rhs)identity_uses[v->rhs]--;
    v->lhs=l;v->rhs=r;
    if(l)identity_uses[l]++;
    if(r)identity_uses[r]++;
    native_ops[at]=op;native_imms[at]=immval;
    native_known[v->result]=op==ICON;
    if(op==ICON)native_literal[v->result]=immval;
}
static int identity_same_pair(NativeSSA a,NativeSSA b){
    return (a.lhs==b.lhs&&a.rhs==b.rhs)||(a.lhs==b.rhs&&a.rhs==b.lhs);
}
static void identity_rewrite(void){
    memset(identity_uses,0,native_capacity*sizeof(*identity_uses));
    for(size_t j=0;j<ni;j++){
        NativeSSA v=native_ssa[j];
        if(v.lhs)identity_uses[v.lhs]++;
        if(v.rhs)identity_uses[v.rhs]++;
    }
    size_t region=0;
    for(size_t j=0;j<ni;j++){
        enum Op op=native_ops[j];
        if(bench_kernel&&(j==prefix||j==timer_end))region=j;
        if(op==READ||op==WRITE||op==EXIT||op==ALOAD||op==ASTORE){region=j+1;continue;}
        NativeSSA root=native_ssa[j];
        if(!root.result||(op!=ADD&&op!=SUB)||root.lhs==root.rhs)continue;
        size_t l=reuse_def[root.lhs],r=reuse_def[root.rhs];
        if(l<region||r<region||l>=j||r>=j||
           native_ops[l]!=MUL||native_ops[r]!=MUL||
           identity_uses[root.lhs]!=1||identity_uses[root.rhs]!=1)continue;
        NativeSSA a=native_ssa[l],b=native_ssa[r];
        size_t first=l<r?l:r,last=l<r?r:l;
        if(op==SUB&&a.lhs==a.rhs&&b.lhs==b.rhs){
            unsigned x=a.lhs,y=b.lhs;
            size_t u=reuse_def[x],v=reuse_def[y];
            /* (x+y)^2-(x-y)^2 = 4*x*y, with operand order preserved. */
            if(u>=region&&v>=region&&native_ops[u]==ADD&&native_ops[v]==SUB&&
               identity_same_pair(native_ssa[u],native_ssa[v])){
                unsigned x1=native_ssa[u].lhs,y1=native_ssa[u].rhs;
                if(reuse_def[x1]<last&&reuse_def[y1]<last){
                    identity_replace(first,ICON,0,0,4);
                    identity_replace(last,MUL,x1,y1,0);
                    identity_replace(j,MUL,native_ssa[last].result,native_ssa[first].result,0);
                    identity_cross++;continue;
                }
            }
            /* x*x-y*y = (x-y)*(x+y). The two squares are exclusive,
             * but their operands may be shared. Do not move operands
             * before their definitions. */
            if(reuse_def[x]<first&&reuse_def[y]<first){
                identity_replace(first,SUB,x,y,0);
                identity_replace(last,ADD,x,y,0);
                identity_replace(j,MUL,native_ssa[first].result,native_ssa[last].result,0);
                identity_square++;continue;
            }
        }
        unsigned x=0,y=0,z=0;
        if(a.lhs==b.lhs){x=a.lhs;y=a.rhs;z=b.rhs;}
        else if(a.lhs==b.rhs){x=a.lhs;y=a.rhs;z=b.lhs;}
        else if(a.rhs==b.lhs){x=a.rhs;y=a.lhs;z=b.rhs;}
        else if(a.rhs==b.rhs){x=a.rhs;y=a.lhs;z=b.lhs;}
        if(!x||reuse_def[y]>=last||reuse_def[z]>=last||reuse_def[x]>=j)continue;
        identity_replace(last,op,y,z,0);
        identity_replace(j,MUL,x,native_ssa[last].result,0);
        identity_factor++;
    }
}
/* V95: bounded polynomial superoptimization over exact Z/(2^64).
 * Four opaque SSA atoms, total degree <=3, <=32 exclusive definitions.
 * Treat shared nodes and earlier effect/timing regions as opaque atoms.
 * Try all 24 variable orders; Horner synthesis with local CSE, then
 * remap topologically to original exclusive definition positions.
 * No new IR positions, no effect motion, no signed arithmetic. */
enum { V95_TERMS=256,V95_NODES=32,V95_ATOMS=4,V95_SYNTH=64,V95_SYNTH_BASE=IMAX+1 };
typedef struct {uint64_t c[V95_TERMS];} V95Poly;
typedef struct {unsigned atom[V95_ATOMS],slots[V95_NODES],count,atoms,work,muls,budget;} V95Tree;
typedef struct {enum Op op;unsigned l,r;uint64_t imm;} V95Node;
typedef struct {V95Node node[V95_SYNTH];unsigned count,work,muls,bad;} V95Expr;
static unsigned v95_rewrites,v95_old_work,v95_new_work,v95_old_mul,v95_new_mul;
static unsigned *v95_region;
static unsigned v95_weight(enum Op op){return op==MUL?3u:1u;}
static unsigned v95_degree(unsigned k){
    return (k&3)+((k>>2)&3)+((k>>4)&3)+((k>>6)&3);
}
static int v95_collect(unsigned id,unsigned allowed,unsigned region,unsigned depth,V95Tree *t,V95Poly *p){
    memset(p,0,sizeof(*p));
    if(!id||!t->budget||depth>V95_NODES)return 0;
    t->budget--;
    unsigned at=reuse_def[id];enum Op op=native_ops[at];NativeSSA v=native_ssa[at];
    int own=v.result==id&&at>=region&&identity_uses[id]<=allowed&&
            (op==ICON||op==ADD||op==SUB||op==MUL);
    if(own){
        if(t->count==V95_NODES)return 0;
        t->slots[t->count++]=at;t->work+=v95_weight(op);t->muls+=op==MUL;
    }
    if(native_known[id]){p->c[0]=native_literal[id];return 1;}
    if(!own){
        unsigned k=0;while(k<t->atoms&&t->atom[k]!=id)k++;
        if(k==t->atoms){if(k==V95_ATOMS)return 0;t->atom[t->atoms++]=id;}
        p->c[1u<<(2*k)]=1;return 1;
    }
    V95Poly a,b;
    if(v.lhs==v.rhs){
        if(!v95_collect(v.lhs,2,region,depth+1,t,&a))return 0;
        b=a;
    }else if(!v95_collect(v.lhs,1,region,depth+1,t,&a)||!v95_collect(v.rhs,1,region,depth+1,t,&b))return 0;
    if(op==ADD||op==SUB){
        for(unsigned i=0;i<V95_TERMS;i++)p->c[i]=op==ADD?a.c[i]+b.c[i]:a.c[i]-b.c[i];
        return 1;
    }
    if(op!=MUL)return 0;
    for(unsigned i=0;i<V95_TERMS;i++)if(a.c[i])
        for(unsigned j=0;j<V95_TERMS;j++)if(b.c[j]){
            if(v95_degree(i)+v95_degree(j)>3)return 0;
            p->c[i+j]+=a.c[i]*b.c[j];
        }
    return 1;
}
static unsigned v95_node(V95Expr *e,enum Op op,unsigned l,unsigned r,uint64_t immval){
    if(e->bad)return 0;
    if(op==ADD||op==MUL){if(l>r){unsigned z=l;l=r;r=z;}}
    for(unsigned i=0;i<e->count;i++){
        V95Node n=e->node[i];
        if(n.op==op&&n.l==l&&n.r==r&&n.imm==immval)return V95_SYNTH_BASE+i;
    }
    if(e->count==V95_SYNTH){e->bad=1;return 0;}
    unsigned i=e->count++;
    e->node[i]=(V95Node){op,l,r,immval};e->work+=v95_weight(op);e->muls+=op==MUL;
    return V95_SYNTH_BASE+i;
}
static int v95_nonzero(const V95Poly *p){
    for(unsigned i=0;i<V95_TERMS;i++)if(p->c[i])return 1;
    return 0;
}
static unsigned v95_horner(const V95Poly *p,const V95Tree *t,const unsigned *order,unsigned depth,V95Expr *e){
    if(e->bad)return 0;
    if(depth==t->atoms)return p->c[0]==1?UINT_MAX:v95_node(e,ICON,0,0,p->c[0]);
    unsigned k=order[depth],shift=2*k,mask=3u<<shift,atom=t->atom[k],acc=0;
    for(unsigned exp=4;exp-->0;){
        V95Poly group={{0}};
        for(unsigned j=0;j<V95_TERMS;j++)if(((j>>shift)&3)==exp)group.c[j&~mask]=p->c[j];
        /* UINT_MAX is an unevaluated literal one, not an SSA ID. */
        if(acc==UINT_MAX)acc=atom;
        else if(acc)acc=v95_node(e,MUL,acc,atom,0);
        if(!v95_nonzero(&group))continue;
        unsigned g=v95_horner(&group,t,order,depth+1,e);
        if(acc&&g==UINT_MAX)g=v95_node(e,ICON,0,0,1);
        if(acc)acc=v95_node(e,ADD,acc,g,0);else acc=g;
    }
    return acc?acc:v95_node(e,ICON,0,0,0);
}
static int v95_slot_compare(const void *a,const void *b){
    unsigned x=*(const unsigned*)a,y=*(const unsigned*)b;return x<y?-1:x>y;
}
static int v95_map(const V95Tree *t,const V95Expr *e,unsigned root,unsigned *where){
    if(!e->count||e->count>t->count)return 0;
    unsigned next=0;
    for(unsigned i=0;i<e->count;i++){
        V95Node v=e->node[i];unsigned dep=0,has=0,ids[2]={v.l,v.r};
        for(unsigned k=0;k<2;k++)if(ids[k]){
            unsigned at;
            if(ids[k]>=V95_SYNTH_BASE){unsigned q=ids[k]-V95_SYNTH_BASE;if(q>=i)return 0;at=where[q];}
            else at=reuse_def[ids[k]];
            if(!has||at>dep)dep=at;
            has=1;
        }
        if(i+1==e->count){if(has&&dep>=root)return 0;where[i]=root;break;}
        while(next<t->count&&(has&&t->slots[next]<=dep))next++;
        if(next>=t->count||t->slots[next]>=root)return 0;
        where[i]=t->slots[next++];
    }
    return 1;
}
static void v95_try_orders(const V95Poly *p,const V95Tree *t,unsigned root,unsigned *order,unsigned depth,unsigned used,V95Expr *best,unsigned *best_where){
    if(depth<t->atoms){
        for(unsigned k=0;k<t->atoms;k++)if(!(used&(1u<<k))){
            order[depth]=k;v95_try_orders(p,t,root,order,depth+1,used|(1u<<k),best,best_where);
        }
        return;
    }
    V95Expr e={0};unsigned result=v95_horner(p,t,order,0,&e),where[V95_SYNTH];
    if(e.bad)return;
    if(result==UINT_MAX)result=v95_node(&e,ICON,0,0,1);
    if(result<V95_SYNTH_BASE){
        unsigned z=v95_node(&e,ICON,0,0,0);result=v95_node(&e,ADD,result,z,0);
    }
    if(e.bad||!e.count||result!=V95_SYNTH_BASE+e.count-1||
       e.work>=t->work||e.muls>t->muls||e.count>t->count||
       (best->count&&e.work>=best->work)||!v95_map(t,&e,root,where))return;
    *best=e;memcpy(best_where,where,e.count*sizeof(*where));
}
static void v95_rewrite(void){
    v95_rewrites=v95_old_work=v95_new_work=v95_old_mul=v95_new_mul=0;
    memset(identity_uses,0,native_capacity*sizeof(*identity_uses));
    unsigned region=0;
    for(size_t j=0;j<ni;j++){
        NativeSSA v=native_ssa[j];enum Op op=native_ops[j];
        if(bench_kernel&&(j==prefix||j==timer_end))region=(unsigned)j;
        v95_region[j]=region;
        if(v.lhs)identity_uses[v.lhs]++;
        if(v.rhs)identity_uses[v.rhs]++;
        if(op==READ||op==WRITE||op==EXIT||op==ALOAD||op==ASTORE)region=(unsigned)j+1;
    }
    /* Later roots first, with a global cap on search work. */
    unsigned tried=0;
    for(size_t j=ni;j-->0&&tried<256;){
        NativeSSA v=native_ssa[j];enum Op op=native_ops[j];
        if(!v.result||(op!=ADD&&op!=SUB&&op!=MUL)||!identity_uses[v.result])continue;
        V95Tree t={0};t.budget=64;V95Poly p;
        if(!v95_collect(v.result,UINT_MAX,v95_region[j],0,&t,&p)||t.count<3||t.muls<2)continue;
        tried++;
        qsort(t.slots,t.count,sizeof(*t.slots),v95_slot_compare);
        V95Expr best={0};unsigned where[V95_SYNTH],order[V95_ATOMS];
        v95_try_orders(&p,&t,(unsigned)j,order,0,0,&best,where);
        if(!best.count)continue;
        unsigned ids[V95_SYNTH];
        for(unsigned k=0;k<best.count;k++)ids[k]=native_ssa[where[k]].result;
        for(unsigned k=0;k<t.count;k++){
            unsigned at=t.slots[k];NativeSSA old=native_ssa[at];
            if(old.lhs)identity_uses[old.lhs]--;
            if(old.rhs)identity_uses[old.rhs]--;
            sv[old.result].type=SSA_VOID;native_known[old.result]=0;
            native_ssa[at]=(NativeSSA){0,0,0};
        }
        for(unsigned k=0;k<best.count;k++){
            V95Node x=best.node[k];unsigned at=where[k],id=ids[k];
            unsigned l=x.l>=V95_SYNTH_BASE?ids[x.l-V95_SYNTH_BASE]:x.l;
            unsigned r=x.r>=V95_SYNTH_BASE?ids[x.r-V95_SYNTH_BASE]:x.r;
            native_ssa[at]=(NativeSSA){id,l,r};sv[id].type=U64;
            if(l)identity_uses[l]++;
            if(r)identity_uses[r]++;
            native_ops[at]=x.op;native_imms[at]=x.op==ICON?x.imm:U64;
            native_known[id]=x.op==ICON;if(x.op==ICON)native_literal[id]=x.imm;
        }
        v95_rewrites++;v95_old_work+=t.work;v95_new_work+=best.work;
        v95_old_mul+=t.muls;v95_new_mul+=best.muls;
    }
}
static void reuse_prune(void){
    memset(reuse_live,0,native_capacity*sizeof(*reuse_live));
    for(size_t j=ni;j-->0;){
        NativeSSA *v=&native_ssa[j];enum Op op=native_ops[j];
        if(v->result&&(op==ICON||op==ADD||op==SUB||op==MUL||op==XOR)&&!reuse_live[v->result]){
            sv[v->result].type=SSA_VOID;*v=(NativeSSA){0,0,0};reuse_dead++;continue;
        }
        if(v->lhs)reuse_live[v->lhs]=1;
        if(v->rhs)reuse_live[v->rhs]=1;
        if(virtual_try){
            VirtualAccess a=virtual_access[j];
            if(a.index)reuse_live[a.index]=1;
            if(a.other)reuse_live[a.other]=1;
        }
    }
}
static int mem_same(unsigned a,unsigned b){
    return a==b||(native_known[a]&&native_known[b]&&native_literal[a]==native_literal[b]);
}
static int mem_disjoint(unsigned a,unsigned b){
    return native_known[a]&&native_known[b]&&native_literal[a]!=native_literal[b];
}
static unsigned mem_find(size_t a,unsigned index){
    if(!ssa_forward)return 0;
    for(unsigned j=0;j<MEM_FACTS;j++){
        MemFact f=mem_fact[a][j];
        if(f.index&&mem_same(f.index,index))return f.value;
    }
    return 0;
}
static void mem_record(size_t a,unsigned index,unsigned value,int store){
    if(!ssa_forward)return;
    unsigned slot=MEM_FACTS;
    for(unsigned j=0;j<MEM_FACTS;j++){
        MemFact *f=&mem_fact[a][j];
        if(f->index&&(mem_same(f->index,index)||(store&&!mem_disjoint(f->index,index))))f->index=0;
        if(!f->index&&slot==MEM_FACTS)slot=j;
    }
    if(slot==MEM_FACTS)slot=0;
    mem_fact[a][slot]=(MemFact){index,value};
}
/* V91: extra registers survive Linux syscall and all native SSA scratch
 * paths. CPUID is entry-only, before allocation values are initialized.
 * RSP, RAX, RCX, RDX, RSI, RDI and R11 remain reserved. */
enum { V91_REGS=8 };
static const unsigned physical[V91_REGS]={8,9,12,13,14,10,15,3};
/* RBP deliberately remains unused in this first candidate. */
static int alloc_v91,alloc_v91_stats,sched_v92,sched_v92_stats;
static unsigned char *v91_remat;
static unsigned *v91_uses,*v91_slot_end;
static unsigned *v91_hint_l,*v91_hint_r;
static unsigned v91_spilled,v91_constants,v91_coalesced,v91_slots;
static unsigned *native_order;
/* The emitter's original instruction positions are mapped by native_order.
 * Interval endpoints are inclusive, except a dying binary operand can
 * donate its register to its result, after all operands are read. */
static int v91_binary(enum Op op){return op==ADD||op==SUB||op==MUL||op==XOR;}
static int v91_commutative(enum Op op){return op==ADD||op==MUL||op==XOR;}
static unsigned v91_rank(unsigned id,unsigned at){
    unsigned end=ai[id].last;
    /* Count remaining uses conservatively (total uses is an upper bound).
     * Prefer spilling sparse distant values; never changes semantics. */
    return (end-at+1)/(1+v91_uses[id]);
}
static unsigned v91_allocate(void){
    unsigned count=0,active[V91_REGS]={0},slots=0;
    v91_spilled=v91_constants=v91_coalesced=0;
    memset(v91_remat,0,native_capacity*sizeof(*v91_remat));memset(v91_uses,0,native_capacity*sizeof(*v91_uses));
    memset(v91_hint_l,0,native_capacity*sizeof(*v91_hint_l));memset(v91_hint_r,0,native_capacity*sizeof(*v91_hint_r));
    for(unsigned id=1;id<=sn;id++)if(sv[id].type<SSA_EFFECT){
        ai[id].reg=ai[id].spill=0;
        alloc_order[count++]=id;
    }
    for(size_t j=0;j<ni;j++){
        unsigned at=native_order[j];NativeSSA v=native_ssa[at];
        if(v.lhs)v91_uses[v.lhs]++;
        if(v.rhs&&v.rhs!=v.lhs)v91_uses[v.rhs]++;
        if(virtual_try){
            VirtualAccess a=virtual_access[at];
            if(a.index)v91_uses[a.index]++;
            if(a.other)v91_uses[a.other]++;
        }
        if(v.result&&v91_binary(native_ops[at])){
            v91_hint_l[v.result]=v.lhs;
            if(v91_commutative(native_ops[at]))v91_hint_r[v.result]=v.rhs;
        }
    }
    qsort(alloc_order,count,sizeof(*alloc_order),alloc_compare);
    for(unsigned j=0;j<count;j++){
        unsigned id=alloc_order[j],at=ai[id].first;
        if(native_known[id]){v91_remat[id]=1;v91_constants++;continue;}
        unsigned free_reg=V91_REGS,donor=V91_REGS;
        for(unsigned k=0;k<V91_REGS;k++){
            if(active[k]&&ai[active[k]].last<at)active[k]=0;
            if(!active[k]&&free_reg==V91_REGS)free_reg=k;
            if(active[k]&&ai[active[k]].last==at&&
               (active[k]==v91_hint_l[id]||active[k]==v91_hint_r[id]))donor=k;
        }
        if(donor<V91_REGS){active[donor]=id;ai[id].reg=donor+1;v91_coalesced++;}
        else if(free_reg<V91_REGS){active[free_reg]=id;ai[id].reg=free_reg+1;}
        else{
            unsigned far=0;
            for(unsigned k=1;k<V91_REGS;k++)
                if(v91_rank(active[k],at)>v91_rank(active[far],at))far=k;
            if(v91_rank(active[far],at)>v91_rank(id,at)){
                unsigned old=active[far];ai[old].reg=0;
                active[far]=id;ai[id].reg=far+1;
            }
        }
    }
    /* Color only the final memory intervals. Free slots may be reused
     * strictly after their previous value's last use. */
    for(unsigned j=0;j<count;j++){
        unsigned id=alloc_order[j];
        if(ai[id].reg||v91_remat[id])continue;
        unsigned k=0;
        for(;k<slots;k++)if(v91_slot_end[k]<ai[id].first)break;
        if(k==slots)slots++;
        v91_slot_end[k]=ai[id].last;ai[id].spill=k+1;v91_spilled++;
    }
    for(unsigned j=0;j<count;j++){
        unsigned id=alloc_order[j];
        if((!!ai[id].reg+!!ai[id].spill+!!v91_remat[id])!=1)fail("V91 allocation invariant");
    }
    v91_slots=slots;return slots;
}
static void native_workspace_begin(void);
static void native_workspace_end(void);
static unsigned native_value(size_t at){
    if(sn+1>=native_capacity||sn+1>=shared_value_capacity)fail("native SSA value limit");
    unsigned id=++sn;sv[id]=(SSAValue){1,U64,at};reuse_def[id]=(unsigned)at;
    ai[id]=(AllocInterval){(unsigned)at,(unsigned)at,0,0};
    return id;
}
static int virtual_key_slot(size_t a,unsigned ix){
    for(unsigned k=0;k<2;k++)if(virtual_keys[a][k].key&&mem_same(virtual_keys[a][k].key,ix))return (int)k;
    for(unsigned k=0;k<2;k++)if(!virtual_keys[a][k].key){virtual_keys[a][k].key=ix;return (int)k;}
    return -1;
}
static int virtual_array_op(size_t j,size_t a,unsigned ix,unsigned value,unsigned *result,int store){
    int k=virtual_key_slot(a,ix);
    if(k<0)return 0;
    VirtualKey *v=&virtual_keys[a][k],*other=&virtual_keys[a][1-k];
    VirtualAccess *e=&virtual_access[j];
    if(!v->checked){
        v->checked=1;
        if(!native_known[ix]||native_literal[ix]>=arrays[a].length){
            e->guard=1;e->index=ix;virtual_guards++;
        }
    }
    if(store){
        /* V83: same SSA value, same key and latest write is idempotent
         * even when the two runtime keys alias. No semantic state change;
         * keep both cached load results and avoid another CMOVE. */
        if(virtual_stable&&v->stamp&&v->value==value&&v->stamp>=other->stamp){
            virtual_stores++;virtual_stable_skips++;return 1;
        }
        v->value=value;v->stamp=(unsigned)j+1;
        v->cached=other->cached=0;virtual_stores++;return 1;
    }
    virtual_loads++;
    if(v->cached){*result=v->cached;virtual_forwarded++;return 1;}
    int select=other->stamp>v->stamp&&!mem_disjoint(v->key,other->key);
    if(!select&&v->value){*result=v->value;virtual_forwarded++;return 1;}
    NativeSSA *node=&native_ssa[j];
    node->result=native_value(j);node->lhs=v->value;
    if(select){
        node->rhs=other->value;e->select=1;e->index=v->key;e->other=other->key;
        virtual_selects++;
    }
    *result=v->cached=node->result;
    return 1;
}
static size_t native_array_elements(void){return virtual_active?0:elements;}
static unsigned native_location(unsigned id,unsigned temp){
    if(alloc_v91&&v91_remat[id]){constant(temp,native_literal[id]);return temp;}
    if(ai[id].reg)return physical[ai[id].reg-1];
    if(!ai[id].spill)fail("native SSA missing location");
    stackmem(0x8b,temp,FRAME+native_array_elements()*8+(ai[id].spill-1)*8);return temp;
}
static void native_save(unsigned id,unsigned reg){
    if(alloc_v91&&v91_remat[id])return;
    if(ai[id].reg)mov(physical[ai[id].reg-1],reg);
    else stackmem(0x89,reg,FRAME+native_array_elements()*8+(ai[id].spill-1)*8);
}
/* Bounded list scheduling over pure SSA regions. All read/write/exit
 * operations and timing boundaries split regions. LOAD/STORE are aliases
 * with no emitted instruction; scheduling never changes their SSA binding.
 * Weights are a heuristic, not measured CPU latency. Rebuild intervals
 * after scheduling and reject increased whole-value spill count. */
enum { SCHED_WINDOW=64 };
static unsigned schedule_window(size_t first,size_t last){
    unsigned nodes[SCHED_WINDOW],rank[SCHED_WINDOW],chosen[SCHED_WINDOW]={0};
    unsigned count=0,changed=0;
    for(size_t j=first;j<last;j++)if(native_ssa[j].result){
        nodes[count]=(unsigned)j;rank[count++]=native_ops[j]==MUL?3:1;
    }
    for(unsigned j=count;j>0;j--){
        unsigned k=j-1;NativeSSA v=native_ssa[nodes[k]];
        for(unsigned i=0;i<k;i++){
            unsigned id=native_ssa[nodes[i]].result;
            if(id==v.lhs||id==v.rhs){
                unsigned cost=rank[k]+(native_ops[nodes[i]]==MUL?3u:1u);
                if(cost>rank[i])rank[i]=cost;
            }
        }
    }
    for(unsigned pos=0;pos<count;pos++){
        unsigned best=count;
        for(unsigned k=0;k<count;k++)if(!chosen[k]){
            NativeSSA v=native_ssa[nodes[k]];int ready=1;
            for(unsigned i=0;i<k;i++)if(!chosen[i]){
                unsigned id=native_ssa[nodes[i]].result;
                if(id==v.lhs||id==v.rhs){ready=0;break;}
            }
            if(ready&&(best==count||rank[k]>rank[best]))best=k;
        }
        if(best==count)fail("SSA scheduling dependency cycle");
        chosen[best]=1;native_order[nodes[pos]]=nodes[best];
        if(best!=pos)changed++;
    }
    return changed;
}
static unsigned native_rebuild_intervals(void){
    for(size_t j=0;j<ni;j++){
        NativeSSA v=native_ssa[native_order[j]];
        if(v.lhs)ai[v.lhs].last=(unsigned)j;
        if(v.rhs)ai[v.rhs].last=(unsigned)j;
        if(virtual_try){
            VirtualAccess a=virtual_access[native_order[j]];
            if(a.index)ai[a.index].last=(unsigned)j;
            if(a.other)ai[a.other].last=(unsigned)j;
        }
        if(v.result)ai[v.result]=(AllocInterval){(unsigned)j,(unsigned)j,0,0};
    }
    return alloc_v91?v91_allocate():allocation_plan(0);
}
static int native_barrier(enum Op op){return op==READ||op==WRITE||op==EXIT||op==ALOAD||op==ASTORE;}
static unsigned native_schedule_plan(unsigned baseline){
    unsigned changed=0;
    for(size_t j=0;j<ni;j++)native_order[j]=(unsigned)j;
    if(!ssa_schedule)return baseline;
    for(size_t first=0;first<ni;){
        enum Op op=ir[first].op;
        if(native_barrier(op)){first++;continue;}
        size_t last=first+1;
        while(last<ni&&last-first<SCHED_WINDOW){
            op=ir[last].op;
            if(native_barrier(op)||
               (bench_kernel&&(last==prefix||last==timer_end)))break;
            last++;
        }
        changed+=schedule_window(first,last);first=last;
    }
    unsigned slots=native_rebuild_intervals(),candidate=slots;
    if(slots>baseline){
        for(size_t j=0;j<ni;j++)native_order[j]=(unsigned)j;
        slots=native_rebuild_intervals();changed=0;
        if(slots!=baseline)fail("SSA schedule rollback invariant");
    }
    if(ssa_schedule_stats)fprintf(stderr,"SSA_SCHEDULE moved=%u baseline_slots=%u candidate_slots=%u accepted_slots=%u\n",changed,baseline,candidate,slots);
    return slots;
}
static unsigned native_build_plan(int reuse){
    native_workspace_begin();
    unsigned env[VMAX]={0},st[SMAX],d=0;sn=0;
    memset(native_ssa,0,native_capacity*sizeof(*native_ssa));
    memset(native_known,0,native_capacity*sizeof(*native_known));memset(mem_fact,0,(narr?narr:1)*sizeof(*mem_fact));
    mem_removed=mem_stores=mem_loads=0;
    memset(virtual_keys,0,(narr?narr:1)*sizeof(*virtual_keys));memset(virtual_access,0,native_capacity*sizeof(*virtual_access));
    virtual_loads=virtual_stores=virtual_guards=virtual_selects=virtual_forwarded=virtual_stable_skips=0;
    memset(reuse_cache,0,sizeof(reuse_cache));reuse_hits=reuse_cancel=reuse_dead=0;
    identity_factor=identity_square=identity_cross=0;
    size_t region=0;
    for(size_t j=0;j<ni;j++){
        if(reuse&&bench_kernel&&(j==prefix||j==timer_end)){memset(reuse_cache,0,sizeof(reuse_cache));region=j;}
        Ins x=ir[j];NativeSSA *v=&native_ssa[j];native_ops[j]=x.op;native_imms[j]=x.arg;
        switch(x.op){
        case ICON:case READ:v->result=native_value(j);st[d++]=v->result;
            if(x.op==ICON){native_known[v->result]=1;native_literal[v->result]=x.arg;}break;
        case LOAD:st[d++]=env[x.arg];break;
        case STORE:env[x.arg]=st[--d];break;
        case ADD:case SUB:case MUL:case XOR:{
            unsigned rhs=st[--d],lhs=st[--d],id=0;
            if(reuse){
                id=reuse_inverse(x.op,lhs,rhs,region);
                if(id)reuse_cancel++;
                else {id=reuse_lookup(x.op,lhs,rhs);if(id)reuse_hits++;}
            }
            if(id){st[d++]=id;break;}
            v->rhs=rhs;v->lhs=lhs;ai[rhs].last=ai[lhs].last=(unsigned)j;
            v->result=native_value(j);st[d++]=v->result;
            if(reuse)reuse_record(x.op,lhs,rhs,v->result);
            break;
        }
        case ALOAD:{
            unsigned ix=st[--d],known=0;
            if(virtual_try){
                if(!virtual_array_op(j,x.arg,ix,0,&known,0))return UINT_MAX;
                st[d++]=known;break;
            }
            known=mem_find(x.arg,ix);
            if(known){st[d++]=known;mem_removed++;break;}
            v->lhs=ix;ai[ix].last=(unsigned)j;v->result=native_value(j);st[d++]=v->result;
            mem_record(x.arg,ix,v->result,0);mem_loads++;break;
        }
        case ASTORE:
            if(virtual_try){
                unsigned value=st[--d],ix=st[--d],unused=0;
                if(!virtual_array_op(j,x.arg,ix,value,&unused,1))return UINT_MAX;
                break;
            }
            v->rhs=st[--d];v->lhs=st[--d];ai[v->rhs].last=ai[v->lhs].last=(unsigned)j;
            mem_record(x.arg,v->lhs,v->rhs,1);mem_stores++;break;
        case WRITE:case EXIT:v->lhs=st[--d];ai[v->lhs].last=(unsigned)j;break;
        default:fail("native SSA unsupported op");
        }
    }
    if(d)fail("native SSA stack");
    if(reuse){if(reuse==2)identity_rewrite();if(reuse==3)v95_rewrite();reuse_prune();for(size_t j=0;j<ni;j++)native_order[j]=(unsigned)j;return native_rebuild_intervals();}
    if(alloc_v91){for(size_t j=0;j<ni;j++)native_order[j]=(unsigned)j;return v91_allocate();}
    return allocation_plan(0);
}
/* V78: deterministic, bounded static plan selection.
 * Explicit target profiles are hypotheses, not calibrated cycle counts.
 * Work includes modeled instructions/moves and spill accesses;
 * depth is the longest dependency path in the scheduled SSA DAG.
 * I/O latency and physical cache/port behavior are not predicted.
 * Compare six candidates, preserve earlier plan on ties, never accept
 * more spill slots than original physical SSA. No execution/profiling.
 */
typedef struct {unsigned mul,mem,spill,depth,work;} CostWeights;
typedef struct {unsigned work,depth,loads,stores,slots,score;} PlanCost;
static const CostWeights cost_weights[]={
    {0,0,0,0,0}, {3,4,4,3,2}, {3,4,5,4,2}, {3,4,4,3,3}
};
static unsigned *cost_depth;
static unsigned measured[7];
static int measured_active;
static void load_cost_profile(const char *path){
    if(measured_active)fail("duplicate cost profile");
    FILE *f=fopen(path,"r");if(!f)fail("cannot open cost profile");
    char magic[32],extra;unsigned long long value;uint64_t key[7];v88_cpu_key(key);
    if(fscanf(f,"%31s",magic)!=1||strcmp(magic,"FIRIN_COST_V88"))fail("invalid cost profile");
    for(unsigned i=0;i<7;i++)if(fscanf(f,"%llu",&value)!=1||value!=key[i])fail("cost profile CPU mismatch");
    for(unsigned i=0;i<7;i++){if(fscanf(f,"%llu",&value)!=1||!value||value>64)fail("invalid cost weight");measured[i]=(unsigned)value;}
    if(fscanf(f," %c",&extra)!=EOF||ferror(f))fail("trailing cost profile data");
    fclose(f);measured_active=1;
}
static PlanCost native_cost(unsigned slots){
    CostWeights w=cost_weights[ssa_cost];
    if(measured_active){w.mul=measured[3];w.mem=measured[5];w.spill=measured[6];}
    PlanCost c={0,0,0,0,slots,0};
    memset(cost_depth,0,native_capacity*sizeof(*cost_depth));
    for(size_t j=0;j<ni;j++){
        unsigned at=native_order[j];NativeSSA v=native_ssa[at];enum Op op=native_ops[at];
        if(!v.result&&!v.lhs&&!v.rhs)continue;
        unsigned l=v.lhs?cost_depth[v.lhs]:0,r=v.rhs?cost_depth[v.rhs]:0;
        unsigned a=(v.lhs&&ai[v.lhs].spill)?1:0,b=(v.rhs&&ai[v.rhs].spill)?1:0;
        if(v.lhs==v.rhs&&v.lhs)b=0; /* conservative one logical operand load */
        unsigned store=v.result&&ai[v.result].spill?1:0;
        unsigned latency=op==MUL?w.mul:op==ALOAD||op==ASTORE?w.mem:1;
        if(measured_active)latency=op==ADD?measured[0]:op==SUB?measured[1]:op==XOR?measured[2]:op==MOD?measured[4]:op==MUL?w.mul:op==ALOAD||op==ASTORE?w.mem:measured[0];
        unsigned work=latency;
        if(v.result&&v.lhs&&(op==ADD||op==SUB||op==MUL||op==XOR)&&
           (!ai[v.result].reg||ai[v.result].reg!=ai[v.lhs].reg))work++;
        c.work+=work;c.loads+=a+b;c.stores+=store;
        unsigned depth=(l+a*w.spill>r+b*w.spill?l+a*w.spill:r+b*w.spill)+latency+store*w.spill;
        if(v.result)cost_depth[v.result]=depth;
        if(depth>c.depth)c.depth=depth;
    }
    c.score=c.work*w.work+c.depth*w.depth+(c.loads+c.stores)*w.spill+slots*w.spill;
    return c;
}
static unsigned cost_build(unsigned mode,unsigned scheduled){
    ssa_schedule=(int)scheduled;
    unsigned slots=native_build_plan((int)mode);
    return native_schedule_plan(slots);
}
static unsigned native_choose_cost(void){
    int saved_schedule=ssa_schedule,saved_stats=ssa_schedule_stats;
    ssa_schedule_stats=0;
    unsigned best=0,base=0;PlanCost winner={0};
    unsigned tried=0;
    for(unsigned k=0;k<6;k++){
        if(auto_budget&&k!=0&&k!=2&&k!=5)continue;
        tried++;
        unsigned slots=cost_build(k/2,k%2);
        PlanCost c=native_cost(slots);
        if(k==0){base=slots;winner=c;}
        int eligible=slots<=base;
        if(k&&eligible&&c.score<winner.score){best=k;winner=c;}
        if(ssa_cost_stats)fprintf(stderr,"SSA_COST candidate=%u work=%u depth=%u loads=%u stores=%u slots=%u score=%u eligible=%d\n",k,c.work,c.depth,c.loads,c.stores,c.slots,c.score,eligible);
    }
    unsigned slots=cost_build(best/2,best%2);
    PlanCost check=native_cost(slots);
    if(slots!=winner.slots||check.score!=winner.score)fail("SSA cost deterministic rebuild invariant");
    /* Compare the same chosen SSA DAG/order under V91 allocation.
     * No extra search over SSA modes, no measured-profile override.
     * Require >=5% modeled benefit, no spill slot/access increase. */
    if(v99_alloc_auto&&auto_budget&&!alloc_v91&&!narr&&!measured_active&&ni<=2048){
        v99_alloc_tried++;
        alloc_v91=1;
        unsigned candidate=native_rebuild_intervals();PlanCost alt=native_cost(candidate);
        int accept=candidate<=slots&&alt.loads+alt.stores<=check.loads+check.stores&&
                   (uint64_t)alt.score*100u<=(uint64_t)check.score*95u&&alt.score<check.score;
        if(accept){slots=candidate;winner=alt;v99_alloc_accepted++;}
        else{
            alloc_v91=0;slots=cost_build(best/2,best%2);
            PlanCost restored=native_cost(slots);
            if(slots!=check.slots||restored.score!=check.score)fail("V99 allocation rollback invariant");
        }
        if(auto_v99_stats)fprintf(stderr,"V99_ALLOC accepted=%d baseline_score=%u candidate_score=%u baseline_slots=%u candidate_slots=%u\n",accept,check.score,alt.score,check.slots,candidate);
    }
    ssa_schedule=saved_schedule;ssa_schedule_stats=saved_stats;
    if(ssa_cost_stats)fprintf(stderr,"SSA_COST selected=%u target=%d score=%u baseline_slots=%u\n",best,ssa_cost,winner.score,base);
    if(auto_budget&&auto_math_stats)fprintf(stderr,"AUTO_PLAN tried=%u selected=%u score=%u baseline_slots=%u slots=%u\n",tried,best,winner.score,base,slots);
    return slots;
}
/* V92: independent final scheduling portfolio. Only pure SSA nodes move,
 * within the original effect/timer regions and bounded 64-IR windows.
 * Model issue width and multiply throughput are explicit hypotheses,
 * not CPU-cycle measurements. Never accept more stack slots or logical
 * spill accesses than the incoming allocated plan. */
typedef struct {unsigned issue,loads,stores,moves,peak,slots;uint64_t score;} V92Cost;
static unsigned *v92_base,*v92_best,*v92_remaining,*v92_ready;
static unsigned *v92_seen,*v92_pos,*v92_region;
static unsigned v92_latency(enum Op op){
    if(measured_active){
        if(op==ADD)return measured[0];
        if(op==SUB)return measured[1];
        if(op==XOR)return measured[2];
        if(op==MUL)return measured[3];
    }
    return op==MUL?3:1;
}
static void v92_count_uses(void){
    memset(v92_remaining,0,native_capacity*sizeof(*v92_remaining));
    for(size_t j=0;j<ni;j++){
        NativeSSA v=native_ssa[j];VirtualAccess a=virtual_access[j];
        if(v.lhs)v92_remaining[v.lhs]++;
        if(v.rhs&&v.rhs!=v.lhs)v92_remaining[v.rhs]++;
        if(virtual_try){if(a.index)v92_remaining[a.index]++;if(a.other)v92_remaining[a.other]++;}
    }
}
static void v92_consume(unsigned id,unsigned *live){
    if(!id)return;
    if(!v92_remaining[id])fail("V92 use count invariant");
    if(!--v92_remaining[id]&&!v91_remat[id]){if(!*live)fail("V92 pressure invariant");--*live;}
}
static void v92_advance(unsigned at,unsigned *live){
    NativeSSA v=native_ssa[at];VirtualAccess a=virtual_access[at];
    v92_consume(v.lhs,live);
    if(v.rhs!=v.lhs)v92_consume(v.rhs,live);
    if(virtual_try){v92_consume(a.index,live);v92_consume(a.other,live);}
    if(v.result&&v92_remaining[v.result]&&!v91_remat[v.result])++*live;
}
static unsigned v92_window(size_t first,size_t last,unsigned mode,unsigned *live){
    unsigned nodes[SCHED_WINDOW],rank[SCHED_WINDOW],chosen[SCHED_WINDOW]={0},finish[SCHED_WINDOW]={0};
    unsigned count=0,changed=0,cursor=0;
    for(size_t j=first;j<last;j++)if(native_ssa[j].result){
        nodes[count]=(unsigned)j;rank[count++]=v92_latency(native_ops[j]);
    }
    for(unsigned j=count;j-->0;){
        NativeSSA v=native_ssa[nodes[j]];
        for(unsigned i=0;i<j;i++){
            unsigned id=native_ssa[nodes[i]].result;
            if(id==v.lhs||id==v.rhs){unsigned q=rank[j]+v92_latency(native_ops[nodes[i]]);if(q>rank[i])rank[i]=q;}
        }
    }
    for(unsigned pos=0;pos<count;pos++){
        unsigned best=count,best_ready=UINT_MAX;int64_t best_score=INT64_MIN;
        for(unsigned k=0;k<count;k++)if(!chosen[k]){
            NativeSSA v=native_ssa[nodes[k]];unsigned ready=0;int ok=1;
            for(unsigned i=0;i<k;i++){
                unsigned id=native_ssa[nodes[i]].result;
                if(id==v.lhs||id==v.rhs){if(!chosen[i]){ok=0;break;}if(finish[i]>ready)ready=finish[i];}
            }
            if(!ok)continue;
            unsigned dies=(v.lhs&&!v91_remat[v.lhs]&&v92_remaining[v.lhs]==1);
            dies+=(v.rhs&&v.rhs!=v.lhs&&!v91_remat[v.rhs]&&v92_remaining[v.rhs]==1);
            unsigned born=v92_remaining[v.result]&&!v91_remat[v.result];
            int pressure=(int)*live+(int)born-(int)dies;
            int excess=pressure>(int)V91_REGS?pressure-(int)V91_REGS:0;
            int64_t score=(int64_t)rank[k]*(mode==1?8:3)+(int64_t)dies*(mode==1?3:12)
                -(int64_t)excess*(mode==1?10:24);
            /* Prefer ready independent work over waiting on a multiply. */
            if(ready>cursor)score-=(int64_t)(ready-cursor)*(mode==1?12:6);
            if(best==count||score>best_score||(score==best_score&&ready<best_ready)){
                best=k;best_score=score;best_ready=ready;
            }
        }
        if(best==count)fail("V92 scheduling cycle");
        if(best_ready>cursor)cursor=best_ready;
        finish[best]=cursor+v92_latency(native_ops[nodes[best]]);
        if((pos&3)==3)cursor++; /* hypothetical four-wide issue */
        chosen[best]=1;native_order[nodes[pos]]=nodes[best];
        v92_advance(nodes[best],live);
        changed+=best!=pos;
    }
    return changed;
}
static unsigned v92_make(unsigned mode){
    unsigned live=0,changed=0;v92_count_uses();
    for(size_t j=0;j<ni;j++)native_order[j]=(unsigned)j;
    for(size_t first=0;first<ni;){
        if(native_barrier(ir[first].op)){v92_advance((unsigned)first,&live);first++;continue;}
        size_t last=first+1;
        while(last<ni&&last-first<SCHED_WINDOW&&!native_barrier(ir[last].op)&&
              !(bench_kernel&&(last==prefix||last==timer_end)))last++;
        changed+=v92_window(first,last,mode,&live);first=last;
    }
    if(live)fail("V92 final pressure invariant");
    return changed;
}
/* Validate permutation, complete dependency order and barrier custody
 * before reallocation. Region numbering prevents movement across any
 * source effect or timing boundary. */
static void v92_validate(void){
    memset(v92_seen,0,native_capacity*sizeof(*v92_seen));unsigned region=0;
    for(size_t j=0;j<ni;j++){
        if(bench_kernel&&(j==prefix||j==timer_end))region++;
        if(native_barrier(ir[j].op))region++;
        v92_region[j]=region;
        if(native_barrier(ir[j].op))region++;
    }
    for(size_t j=0;j<ni;j++){
        unsigned at=native_order[j];
        if(at>=ni||v92_seen[at])fail("V92 order not a permutation");
        v92_seen[at]=1;v92_pos[at]=(unsigned)j;
        if(v92_region[j]!=v92_region[at]||(native_barrier(ir[at].op)&&at!=j))fail("V92 effect boundary");
    }
    for(size_t j=0;j<ni;j++){
        unsigned at=native_order[j];NativeSSA v=native_ssa[at];VirtualAccess a=virtual_access[at];
        unsigned ids[4]={v.lhs,v.rhs,virtual_try?a.index:0,virtual_try?a.other:0};
        for(unsigned i=0;i<4;i++)if(ids[i]&&v92_pos[reuse_def[ids[i]]]>=j)fail("V92 use before definition");
    }
}
static V92Cost v92_cost(unsigned slots){
    V92Cost c={0,0,0,0,0,slots,0};
    unsigned clock=0,issued=0,mul_ready=0,live=0,tail=0;
    memset(v92_ready,0,native_capacity*sizeof(*v92_ready));v92_count_uses();
    for(size_t j=0;j<ni;j++){
        unsigned at=native_order[j];NativeSSA v=native_ssa[at];enum Op op=native_ops[at];
        VirtualAccess a=virtual_access[at];
        unsigned ids[4]={v.lhs,v.rhs,virtual_try?a.index:0,virtual_try?a.other:0};
        unsigned ready=0;
        for(unsigned i=0;i<4;i++)if(ids[i]){
            unsigned id=ids[i];
            if(v92_ready[id]>ready)ready=v92_ready[id];
            /* Actual virtual guard and select may reload the same key. */
            if(i!=1||id!=ids[0])c.loads+=ai[id].spill!=0;
        }
        c.stores+=v.result&&ai[v.result].spill;
        if(v.result&&v91_binary(op)&&(!ai[v.result].reg||
           (ai[v.result].reg!=ai[v.lhs].reg&&(!v91_commutative(op)||ai[v.result].reg!=ai[v.rhs].reg))))c.moves++;
        int barrier=native_barrier(ir[at].op)||(bench_kernel&&(j==prefix||j==timer_end));
        if(barrier){if(tail>clock)clock=tail;issued=0;}
        if(v.result||barrier){
            if(ready>clock){clock=ready;issued=0;}
            if(op==MUL&&mul_ready>clock){clock=mul_ready;issued=0;}
            if(issued==4){clock++;issued=0;}
            unsigned latency=v92_latency(op);
            if(v.result&&v91_remat[v.result])latency=0;
            if(v.result&&ai[v.result].spill)latency+=4;
            if(v.result)v92_ready[v.result]=clock+latency;
            if(clock+latency>tail)tail=clock+latency;
            if(op==MUL)mul_ready=clock+1;
            if(latency)issued++;
        }
        v92_advance(at,&live);if(live>c.peak)c.peak=live;
    }
    c.issue=tail>clock?tail:clock;
    c.score=(uint64_t)c.issue*4+(uint64_t)(c.loads+c.stores)*8+c.moves+(uint64_t)c.peak*2+slots*4;
    return c;
}
static unsigned v92_select(unsigned slots){
    if(!sched_v92||!alloc_v91)return slots;
    memcpy(v92_base,native_order,ni*sizeof(*native_order));
    v92_validate();V92Cost baseline=v92_cost(slots),best=baseline;
    memcpy(v92_best,v92_base,ni*sizeof(*native_order));unsigned selected=0,moved=0;
    for(unsigned mode=1;mode<=2;mode++){
        memcpy(native_order,v92_base,ni*sizeof(*native_order));(void)native_rebuild_intervals();
        unsigned changes=v92_make(mode);
        v92_validate();unsigned candidate=native_rebuild_intervals();V92Cost cost=v92_cost(candidate);
        int eligible=cost.slots<=baseline.slots&&cost.loads+cost.stores<=baseline.loads+baseline.stores;
        if(eligible&&cost.score<best.score){best=cost;selected=mode;moved=changes;memcpy(v92_best,native_order,ni*sizeof(*native_order));}
        if(sched_v92_stats)fprintf(stderr,"V92_CANDIDATE mode=%u moved=%u score=%llu issue=%u loads=%u stores=%u slots=%u peak=%u eligible=%d\n",mode,changes,(unsigned long long)cost.score,cost.issue,cost.loads,cost.stores,cost.slots,cost.peak,eligible);
    }
    memcpy(native_order,v92_best,ni*sizeof(*native_order));v92_validate();
    unsigned accepted=native_rebuild_intervals();V92Cost check=v92_cost(accepted);
    if(check.score!=best.score||accepted!=best.slots)fail("V92 deterministic rollback invariant");
    if(sched_v92_stats)fprintf(stderr,"V92_SCHEDULE selected=%u moved=%u baseline=%llu score=%llu base_slots=%u slots=%u base_access=%u access=%u issue=%u peak=%u\n",selected,moved,(unsigned long long)baseline.score,(unsigned long long)best.score,baseline.slots,accepted,baseline.loads+baseline.stores,best.loads+best.stores,best.issue,best.peak);
    return accepted;
}
/* Native plans may be rebuilt repeatedly (cost/rollback). Their storage
 * is stable for the whole codegen phase; every plan resets its own facts.
 * One SSA value per verified IR instruction plus reserved ID zero. */
static void native_workspace_end(void){
    free(native_ssa);native_ssa=NULL;
    free(native_ops);native_ops=NULL;
    free(native_imms);native_imms=NULL;
    free(native_known);native_known=NULL;
    free(native_literal);native_literal=NULL;
    free(virtual_access);virtual_access=NULL;
    free(reuse_def);reuse_def=NULL;
    free(reuse_live);reuse_live=NULL;
    free(identity_uses);identity_uses=NULL;
    free(v95_region);v95_region=NULL;
    free(v91_remat);v91_remat=NULL;
    free(v91_uses);v91_uses=NULL;
    free(v91_slot_end);v91_slot_end=NULL;
    free(v91_hint_l);v91_hint_l=NULL;
    free(v91_hint_r);v91_hint_r=NULL;
    free(native_order);native_order=NULL;
    free(cost_depth);cost_depth=NULL;
    free(v92_base);v92_base=NULL;
    free(v92_best);v92_best=NULL;
    free(v92_remaining);v92_remaining=NULL;
    free(v92_ready);v92_ready=NULL;
    free(v92_seen);v92_seen=NULL;
    free(v92_pos);v92_pos=NULL;
    free(v92_region);v92_region=NULL;
    free(mem_fact);mem_fact=NULL;free(virtual_keys);virtual_keys=NULL;
    if(native_capacity)shared_values_end();
    native_capacity=0;
}
static void native_workspace_begin(void){
    if(!ni||ni>IMAX)fail("native workspace limit");
    size_t capacity=ni+1;
    if(native_capacity){
        if(native_capacity!=capacity||shared_value_capacity!=capacity)fail("native workspace custody");
        return;
    }
    shared_values_begin(capacity);
    FirinWorkspaceSlot slots[]={
        {capacity,sizeof(*native_ssa),NULL},
        {capacity,sizeof(*native_ops),NULL},
        {capacity,sizeof(*native_imms),NULL},
        {capacity,sizeof(*native_known),NULL},
        {capacity,sizeof(*native_literal),NULL},
        {capacity,sizeof(*virtual_access),NULL},
        {capacity,sizeof(*reuse_def),NULL},
        {capacity,sizeof(*reuse_live),NULL},
        {capacity,sizeof(*identity_uses),NULL},
        {capacity,sizeof(*v95_region),NULL},
        {capacity,sizeof(*v91_remat),NULL},
        {capacity,sizeof(*v91_uses),NULL},
        {capacity,sizeof(*v91_slot_end),NULL},
        {capacity,sizeof(*v91_hint_l),NULL},
        {capacity,sizeof(*v91_hint_r),NULL},
        {capacity,sizeof(*native_order),NULL},
        {capacity,sizeof(*cost_depth),NULL},
        {capacity,sizeof(*v92_base),NULL},
        {capacity,sizeof(*v92_best),NULL},
        {capacity,sizeof(*v92_remaining),NULL},
        {capacity,sizeof(*v92_ready),NULL},
        {capacity,sizeof(*v92_seen),NULL},
        {capacity,sizeof(*v92_pos),NULL},
        {capacity,sizeof(*v92_region),NULL},
        {narr?narr:1,sizeof(*mem_fact),NULL},
        {narr?narr:1,sizeof(*virtual_keys),NULL}
    };
    if(!firin_group_allocate(slots,sizeof(slots)/sizeof(*slots))){
        shared_values_end();fail("native workspace allocation failed");
    }
    native_ssa=slots[0].data;
    native_ops=slots[1].data;
    native_imms=slots[2].data;
    native_known=slots[3].data;
    native_literal=slots[4].data;
    virtual_access=slots[5].data;
    reuse_def=slots[6].data;
    reuse_live=slots[7].data;
    identity_uses=slots[8].data;
    v95_region=slots[9].data;
    v91_remat=slots[10].data;
    v91_uses=slots[11].data;
    v91_slot_end=slots[12].data;
    v91_hint_l=slots[13].data;
    v91_hint_r=slots[14].data;
    native_order=slots[15].data;
    cost_depth=slots[16].data;
    v92_base=slots[17].data;
    v92_best=slots[18].data;
    v92_remaining=slots[19].data;
    v92_ready=slots[20].data;
    v92_seen=slots[21].data;
    v92_pos=slots[22].data;
    v92_region=slots[23].data;
    mem_fact=slots[24].data;virtual_keys=slots[25].data;
    native_capacity=capacity;
}
static int native_ssa_generate(void){
    if(!ssa_native||!optimize||!direct_regs||(narr&&!ssa_memory)||nfunc||(bench_tsc&&!bench_ssa_tsc))return 0;
    for(size_t j=0;j<nv;j++)if(local_types[j]!=U64)return 0;
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        if(x.op==ICON||x.op==READ||x.op==LOAD||x.op==STORE||x.op==WRITE||x.op==EXIT||(ssa_memory&&(x.op==ALOAD||x.op==ASTORE)))continue;
        if(!direct_binary(x))return 0;
    }
    plan_timer();
    unsigned slots;
    virtual_active=virtual_try=0;
    if(ssa_virtual&&narr&&ssa_forward&&!ssa_cost&&!ssa_identity&&!ssa_schedule){
        unsigned baseline=native_build_plan(0);
        virtual_try=1;
        slots=native_build_plan(1);
        unsigned loads=virtual_loads,stores=virtual_stores,guards=virtual_guards,selects=virtual_selects,forwarded=virtual_forwarded;
        virtual_active=slots!=UINT_MAX&&slots<=baseline&&(loads||stores);
        if(ssa_virtual_stats)fprintf(stderr,"SSA_VIRTUAL accepted=%d baseline_slots=%u candidate_slots=%u loads=%u stores=%u guards=%u selects=%u forwarded=%u\n",virtual_active,baseline,slots,loads,stores,guards,selects,forwarded);
        if(virtual_stable_stats)fprintf(stderr,"SSA_STABLE accepted=%d skipped=%u selects=%u\n",virtual_active,virtual_stable_skips,selects);
        if(!virtual_active){virtual_try=0;slots=native_build_plan(0);if(slots!=baseline)fail("SSA virtual rollback invariant");slots=native_schedule_plan(slots);}
    }else if(ssa_cost)slots=native_choose_cost();
    else{
    slots=native_build_plan(0);int chosen_mode=0;
    if(ssa_reuse){
        unsigned baseline=slots;
        slots=native_build_plan(1);
        unsigned candidate=slots,hits=reuse_hits,cancel=reuse_cancel,dead=reuse_dead;
        int accepted=slots<=baseline;if(accepted)chosen_mode=1;
        if(!accepted){slots=native_build_plan(0);if(slots!=baseline)fail("SSA reuse rollback invariant");}
        if(ssa_reuse_stats)fprintf(stderr,"SSA_REUSE hits=%u cancel=%u dead=%u baseline_slots=%u candidate_slots=%u accepted=%d\n",hits,cancel,dead,baseline,candidate,accepted);
    }
    if(ssa_identity){
        unsigned baseline=slots;
        slots=native_build_plan(2);
        unsigned candidate=slots,factor=identity_factor,square=identity_square,cross=identity_cross;
        int accepted=slots<=baseline&&(factor||square||cross);
        if(!accepted){slots=native_build_plan(chosen_mode);if(slots!=baseline)fail("SSA identity rollback invariant");}else chosen_mode=2;
        if(ssa_identity_stats)fprintf(stderr,"SSA_IDENTITY factor=%u square=%u cross=%u baseline_slots=%u candidate_slots=%u accepted=%d\n",factor,square,cross,baseline,candidate,accepted);
    }
    slots=native_schedule_plan(slots);
    if(super_v95&&!narr){
        unsigned baseline=slots;V92Cost before=v92_cost(slots);
        slots=native_build_plan(3);slots=native_schedule_plan(slots);
        V92Cost after=v92_cost(slots);
        unsigned rewrites=v95_rewrites,oldwork=v95_old_work,newwork=v95_new_work,oldmul=v95_old_mul,newmul=v95_new_mul;
        int accepted=rewrites&&slots<=baseline&&after.loads+after.stores<=before.loads+before.stores&&after.score<before.score;
        if(!accepted){slots=native_build_plan(chosen_mode);slots=native_schedule_plan(slots);if(slots!=baseline)fail("V95 rollback invariant");}
        if(super_v95_stats)fprintf(stderr,"V95_SUPER accepted=%d rewrites=%u work_before=%u work_after=%u mul_before=%u mul_after=%u baseline_slots=%u slots=%u baseline_score=%llu candidate_score=%llu\n",accepted,rewrites,oldwork,newwork,oldmul,newmul,baseline,slots,(unsigned long long)before.score,(unsigned long long)after.score);
    }
    }
    slots=v92_select(slots);
    if(alloc_v91&&alloc_v91_stats)fprintf(stderr,"V91_ALLOC registers=%u slots=%u spilled=%u remat=%u coalesced=%u\n",V91_REGS,v91_slots,v91_spilled,v91_constants,v91_coalesced);
    timer_base=FRAME+native_array_elements()*8+slots*8;
    OP(0x48,0x81,0xec);imm(timer_base+(bench_kernel?24:0),4);
    if(bench_ssa_tsc)tsc_require();
    if(native_array_elements()){OP(0x48,0x8d,0xbc,0x24);imm(FRAME,4);constant(0,0);constant(1,elements);OP(0xfc,0xf3,0x48,0xab);}
    if(ssa_memory_stats)fprintf(stderr,"SSA_MEMORY loads=%u stores=%u forwarded=%u\n",mem_loads,mem_stores,mem_removed);
    for(size_t j=0;j<ni;j++){
        if(bench_kernel&&j==prefix)timer_stamp(0);
        if(bench_kernel&&j==timer_end)timer_stamp(1);
        unsigned at=native_order[j];Ins x=ir[at];x.op=native_ops[at];x.arg=native_imms[at];NativeSSA v=native_ssa[at];unsigned dst,l,r;
        switch(x.op){
        case ICON:
            if(!v.result||(alloc_v91&&v91_remat[v.result]))break;
            dst=ai[v.result].reg?physical[ai[v.result].reg-1]:0;
            constant(dst,x.arg);native_save(v.result,dst);break;
        case READ:
            syscall_io(0,0);dst=ai[v.result].reg?physical[ai[v.result].reg-1]:0;
            stackmem(0x8b,dst,520);native_save(v.result,dst);break;
        case LOAD:case STORE:break;
        case ALOAD:
            if(virtual_active){
                VirtualAccess a=virtual_access[at];
                if(a.guard)array_guard(native_location(a.index,1),x.arg);
                if(!v.result)break;
                if(v.lhs)mov(0,native_location(v.lhs,0));else constant(0,0);
                if(a.select){
                    mov(1,native_location(v.rhs,1));
                    l=native_location(a.index,2);r=native_location(a.other,6);
                    rr(0x39,l,r);
                    OP(0x48,0x0f,0x44,0xc1); /* cmove rax,rcx */
                }
                native_save(v.result,0);break;
            }
            if(!v.result)break;
            l=native_location(v.lhs,1);array_guard(l,x.arg);
            dst=ai[v.result].reg?physical[ai[v.result].reg-1]:0;
            arraymem(0x8b,dst,l,x.arg);native_save(v.result,dst);break;
        case ASTORE:
            if(virtual_active){
                VirtualAccess a=virtual_access[at];
                if(a.guard)array_guard(native_location(a.index,1),x.arg);
                break;
            }
            l=native_location(v.lhs,0);r=native_location(v.rhs,1);
            array_guard(l,x.arg);arraymem(0x89,r,l,x.arg);break;
        case ADD:case SUB:case MUL:case XOR:
            if(!v.result)break;
            l=native_location(v.lhs,0);
            dst=ai[v.result].reg?physical[ai[v.result].reg-1]:0;
            if(eq_v98&&alloc_v91&&x.op==MUL&&v91_remat[v.rhs]){
                size_t first=n;mov(dst,l);
                if(v98_multiply(dst,native_literal[v.rhs])){native_save(v.result,dst);break;}
                n=first;
            }
            r=native_location(v.rhs,1);
            /* A coalesced RHS would be destroyed by mov(dst,l). Swap only
             * commutative operands; otherwise preserve it in scratch. */
            if(alloc_v91&&dst==r&&l!=r){
                if(v91_commutative(x.op)){unsigned t=l;l=r;r=t;}
                else {mov(11,r);r=11;}
            }
            if(alloc_v91&&v91_remat[v.rhs]&&dst!=r){
                /* Existing strength_imm can use R11; l and dst remain safe. */
                mov(dst,l);
                if(!strength_imm(dst,x,native_literal[v.rhs]))pure_reg(x,dst,r);
            }else {mov(dst,l);pure_reg(x,dst,r);}
            native_save(v.result,dst);break;
        case WRITE:
            l=native_location(v.lhs,0);stackmem(0x89,l,520);syscall_io(1,0);
            if(bench_kernel){stackmem(0x8b,0,timer_base+16);stackmem(0x89,0,520);syscall_io(1,0);}
            break;
        case EXIT:
            mov(7,native_location(v.lhs,0));constant(0,60);OP(0x0f,0x05);break;
        default:fail("native SSA emission");
        }
    }
    if(nio_fail){
        size_t cold=n;constant(0,60);constant(7,74);OP(0x0f,0x05);
        for(size_t j=0;j<nio_fail;j++){
            patch_near(io_fail_sites[j],cold);
        }
    }
    return 1;
}
/* V79 opt-in policy, not automatic cross-machine ISA specialization.
 * CPUID identifies the compiler host for heuristic weights only.
 * All generated SIMD paths keep their existing runtime ISA guards.
 * Explicit --ssa-* modes retain precedence over automatic backend choice.
 * Unsupported or small IR stays on legacy, with matched V71/V72/V73/V75
 * arithmetic transforms; no speculative V74 narrowing or V69 LEA.
 * Limit automatic plan search to three candidates, no program execution. */
static int host_cost_target(void){
#if defined(__i386__) || defined(__x86_64__)
    unsigned a,b,c,d;
    if(__get_cpuid(0,&a,&b,&c,&d)){
        if(b==UINT32_C(0x756e6547)&&d==UINT32_C(0x49656e69)&&c==UINT32_C(0x6c65746e))return 2;
        if(b==UINT32_C(0x68747541)&&d==UINT32_C(0x69746e65)&&c==UINT32_C(0x444d4163))return 3;
    }
#endif
    return 1;
}
static void auto_math_policy(void){
    if(!auto_math)return;
    int target=auto_target?auto_target:host_cost_target();
    if(!optimize||!direct_regs){
        if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=disabled arithmetic=0\n",target);
        return;
    }
    if(ssa_native){
        if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=explicit arithmetic=0\n",target);
        return;
    }
    int eligible=!nfunc&&(!bench_tsc||bench_ssa_tsc);
    unsigned arithmetic=0,access=0;
    for(size_t j=0;j<nv;j++)if(local_types[j]!=U64)eligible=0;
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        if(direct_binary(x)){if(j>=prefix)arithmetic++;continue;}
        if(x.op==ALOAD||x.op==ASTORE){if(j>=prefix)access++;continue;}
        if(x.op!=ICON&&x.op!=READ&&x.op!=LOAD&&x.op!=STORE&&x.op!=WRITE&&x.op!=EXIT)eligible=0;
    }
    /* V83 conservative regression experiment. The preflight reuses the
     * existing bounded symbolic SSA plan but emits no code. Large scalar
     * chains without enough exact reuse/cancellation evidence stay on
     * the original backend. Array control-flow stays on the original
     * policy, avoiding unmeasured interactions with vector loop matching.
     * Thresholds are explicit hypotheses, not calibrated guarantees. */
    if(auto_safe&&eligible&&!narr&&common_expr&&strength_reduce&&arithmetic>=128){
        plan_timer();
        virtual_try=virtual_active=0;
        (void)native_build_plan(1);
        unsigned savings=reuse_hits+reuse_cancel;
        int reject=savings<=arithmetic/16;
        if(auto_safe_stats)fprintf(stderr,"AUTO_SAFE arithmetic=%u savings=%u rejected=%d\n",arithmetic,savings,reject);
        if(reject){
            if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=legacy arithmetic=%u\n",target,arithmetic);
            return;
        }
    }
    if(auto_safe&&!eligible&&narr){
        if(auto_safe_stats)fprintf(stderr,"AUTO_SAFE array_control_flow=1\n");
        if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=legacy arithmetic=%u\n",target,arithmetic);
        return;
    }
    if(eligible&&common_expr&&strength_reduce&&(arithmetic>=32||access>=16)){
        ssa_native=1;ssa_memory=narr!=0;ssa_cost=target;auto_budget=1;
        if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=ssa arithmetic=%u\n",target,arithmetic);
        return;
    }
    if(strength_reduce){small_state=1;magic_rem=1;runtime_rem=1;affine_fusion=1;}
    if(auto_math_stats)fprintf(stderr,"AUTO_MATH target=%d backend=legacy arithmetic=%u\n",target,arithmetic);
}
/* V86: minimal entry backend for bounded total straight-line u64 IR.
 * No calls, memory arrays, branches, traps, or live expression values
 * across I/O. Preserve exact individual 8-byte syscalls and status 74.
 * rsi/rdx hold the persistent buffer/count; four scratch registers
 * do not alias the nine local registers. No executable stack or
 * writable executable segment; normal ELF header remains unchanged.
 * Constant local values are represented only in the compiler.
 */
typedef struct {uint64_t value;int known;} MicroValue;
static const unsigned micro_regs[]={0,1,7,11};
static int micro_eligible(unsigned *io){
    if(!micro_start||!optimize||!direct_regs||!io_fast||!const_fold||
       !strength_reduce||!dead_stores||bench_kernel||bench_tsc||narr||nfunc||
       ssa_native||auto_math||poly_block||ni>512)return 0;
    for(size_t j=0;j<nv;j++)if(local_types[j]!=U64)return 0;
    unsigned d=0;*io=0;
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        if(x.op==LOAD||x.op==ICON){if(++d>4)return 0;}
        else if(x.op==READ){if(d)return 0;d=1;(*io)++;}
        else if(direct_binary(x)){if(d<2)return 0;d--;}
        else if(x.op==STORE||x.op==WRITE||x.op==EXIT){
            if(d!=1)return 0;
            d=0;if(x.op==WRITE)(*io)++;
            if(x.op==EXIT&&j+1!=ni)return 0;
        }else return 0;
    }
    return !d&&ni&&ir[ni-1].op==EXIT;
}
static void micro_materialize(MicroValue v,unsigned reg){if(v.known)constant(reg,v.value);}
static void micro_io(int write){
    if(write){constant(0,1);OP(0x89,0xc7);}
    else OP(0x31,0xc0,0x31,0xff);
    OP(0x0f,0x05,0x48,0x83,0xf8,8);
    if(nio_fail>=sizeof(io_fail_sites)/sizeof(*io_fail_sites))fail("I/O fixup limit");
    io_fail_sites[nio_fail++]=near_cond(0x85);
}
static int micro_generate(void){
    unsigned io=0;
    if(!micro_eligible(&io))return 0;
    MicroValue env[VMAX]={0},st[4];
    unsigned d=0,folded=0,stores=0;
    if(io){
        OP(0x50); /* reserve exactly eight bytes, contents initially irrelevant */
        OP(0x48,0x89,0xe6); /* mov rsi,rsp */
        constant(2,8);
    }
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        switch(x.op){
        case ICON:st[d++]=(MicroValue){x.arg,1};break;
        case LOAD:
            st[d]=env[x.arg];
            if(!st[d].known)mov(micro_regs[d],locals[x.arg]);
            d++;break;
        case READ:
            micro_io(0);stackmem(0x8b,0,0);
            st[d++]=(MicroValue){0,0};break;
        case ADD:case SUB:case MUL:case XOR:{
            MicroValue *a=&st[d-2],b=st[d-1];
            unsigned l=micro_regs[d-2],r=micro_regs[d-1];
            if(a->known&&b.known){
                uint64_t v=a->value;
                a->value=x.op==ADD?v+b.value:x.op==SUB?v-b.value:x.op==MUL?v*b.value:v^b.value;
                folded++;
            }else{
                micro_materialize(*a,l);
                if(!b.known||!strength_imm(l,x,b.value)){
                    micro_materialize(b,r);pure_reg(x,l,r);
                }
                *a=(MicroValue){0,0};
            }
            d--;break;
        }
        case STORE:
            env[x.arg]=st[--d];
            if(env[x.arg].known)stores++;
            else mov(locals[x.arg],0);
            break;
        case WRITE:
            micro_materialize(st[--d],0);stackmem(0x89,0,0);micro_io(1);break;
        case EXIT:
            if(st[--d].known)constant(7,st[d].value);else mov(7,0);
            constant(0,60);OP(0x0f,0x05);break;
        default:fail("micro entry verification invariant");
        }
    }
    if(nio_fail){
        size_t cold=n;constant(0,60);constant(7,74);OP(0x0f,0x05);
        for(size_t j=0;j<nio_fail;j++)patch_near(io_fail_sites[j],cold);
    }
    if(micro_stats)fprintf(stderr,"MICRO_START frame=%u io=%u folded=%u constant_stores=%u code=%zu\n",io?8u:0u,io,folded,stores,n);
    return 1;
}
/* Opt-in bounded portfolio. Explicit SSA retains precedence. No program
 * execution, no external training, no calibration file is required. */
static void auto_v89_policy(void){
    if(!auto_v89||!optimize||!direct_regs||ssa_native)return;
    unsigned arithmetic=0,access=0;int linear=!nfunc;
    for(size_t j=prefix;j<ni;j++){
        enum Op op=ir[j].op;
        if(direct_binary(ir[j]))arithmetic++;
        else if(op==ALOAD||op==ASTORE)access++;
        else if(op!=LOAD&&op!=STORE&&op!=ICON&&op!=READ&&op!=WRITE&&op!=EXIT)linear=0;
    }
    if(!measured_active){
        poly_block=1;plan_timer();poly_probe=1;
        size_t poly=polynomial_block(prefix);poly_probe=0;
        if(poly){
            auto_math=0;micro_start=0;
            if(auto_v89_stats)fprintf(stderr,"V89_AUTO polynomial\n");
            return;
        }
        if(linear&&narr&&access>=16){
            ssa_native=1;ssa_memory=1;ssa_virtual=1;virtual_stable=1;
            if(auto_v89_stats)fprintf(stderr,"V89_AUTO virtual\n");
            return;
        }
        if(linear&&!narr&&arithmetic<=8&&!bench_kernel){
            micro_start=1;
            if(auto_v89_stats)fprintf(stderr,"V89_AUTO micro-candidate\n");
        }
    }
    if(!linear){
        affine_power=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;
        if(auto_v89_stats)fprintf(stderr,"V89_AUTO guarded-loops\n");
    }else if(auto_v89_stats)fprintf(stderr,"V89_AUTO safe-ssa-candidate\n");
    auto_math=1;auto_safe=1;
}
/* V96 sparse executable-edge constant propagation over verified
 * main-body basic blocks. Each join intersects constants from ALL
 * discovered executable predecessors; loop backedges can only lose
 * precision, never recover it. Unknown conditions expose both edges.
 * Preserve prefix, effects/traps and timing contract. No calls/arrays
 * in this candidate; no general global register allocation. */
typedef struct {uint64_t value[VMAX];unsigned known;} V96Facts;
typedef struct {uint64_t value;unsigned known;} V96Value;
/* One zeroed slot per verified instruction plus the queue sentinel.
 * Stable addresses for the duration of this pass, no static maximum-sized
 * V96 arrays and no relocation while the pass is running. */
typedef struct {
    V96Facts in;
    unsigned char leader,reach,queued,drop,replace,in_loop;
    unsigned end,queue,map;
    uint64_t literal;
    Ins output;
    int delta;
} V96Slot;
static V96Slot *v96_ws;
static void v96_release(void){free(v96_ws);v96_ws=NULL;}
static unsigned v96_head,v96_tail,v96_updates;
static void v96_enqueue(unsigned at){
    if(at>=ni)fail("V96 queue index");
    if(v96_ws[at].queued)return;
    unsigned next=(v96_tail+1)%(ni+1);
    if(next==v96_head)fail("V96 queue overflow");
    v96_ws[v96_tail].queue=at;v96_tail=next;v96_ws[at].queued=1;
}
static void v96_merge(unsigned at,const V96Facts *incoming){
    if(at>=ni||!v96_ws[at].leader)fail("V96 edge invariant");
    if(!v96_ws[at].reach){
        v96_ws[at].reach=1;v96_ws[at].in=*incoming;v96_enqueue(at);v96_updates++;return;
    }
    unsigned known=v96_ws[at].in.known&incoming->known;
    for(unsigned k=0;k<nv;k++)if((known&(1u<<k))&&v96_ws[at].in.value[k]!=incoming->value[k])known&=~(1u<<k);
    if(known!=v96_ws[at].in.known){v96_ws[at].in.known=known;v96_enqueue(at);v96_updates++;}
}
static V96Value v96_binary(Ins x,V96Value a,V96Value b){
    V96Value v={0,0};
    if(!a.known||!b.known||(x.op==MOD&&!b.value))return v;
    v.known=1;
    switch(x.op){
    case ADD:v.value=a.value+b.value;break;
    case SUB:v.value=a.value-b.value;break;
    case MUL:v.value=a.value*b.value;break;
    case XOR:v.value=a.value^b.value;break;
    case MOD:v.value=a.value%b.value;break;
    case LT:v.value=a.value<b.value;break;
    case EQ:v.value=a.value==b.value;break;
    case NE:v.value=a.value!=b.value;break;
    default:fail("V96 binary invariant");
    }
    if(x.op<LT)v.value&=fold_mask((enum Type)x.arg);
    return v;
}
static void v96_walk(unsigned start,int final,unsigned *branches,unsigned *loads){
    V96Facts f=v96_ws[start].in;V96Value stack[SMAX];unsigned d=0,stmt=start;
    unsigned end=v96_ws[start].end;
    for(unsigned j=start;j<end;j++){
        Ins x=ir[j];V96Value a,b,v={0,0};
        switch(x.op){
        case ICON:case BCON:stack[d++]=(V96Value){x.arg,1};break;
        case READ:stack[d++]=v;break;
        case LOAD:
            v=(V96Value){f.value[x.arg],(f.known>>x.arg)&1u};stack[d++]=v;
            /* Keep final timed LOAD/WRITE/ICON/EXIT shape untouched. */
            if(final&&v.known&&j>=prefix&&local_types[x.arg]==U64&&(!bench_kernel||j+4<ni)){
                v96_ws[j].replace=1;v96_ws[j].literal=v.value;(*loads)++;
            }
            break;
        case CAST:stack[d-1].value&=fold_mask((enum Type)x.arg);break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:
            b=stack[--d];a=stack[d-1];stack[d-1]=v96_binary(x,a,b);break;
        case STORE:
            a=stack[--d];f.known&=~(1u<<x.arg);
            if(a.known){f.known|=1u<<x.arg;f.value[x.arg]=a.value;}
            stmt=j+1;break;
        case WRITE:case EXIT:--d;stmt=j+1;break;
        case JMP:
            if(!final)v96_merge((unsigned)x.arg,&f);
            return;
        case JZ:
            a=stack[--d];
            if(!final){
                if(!a.known||!a.value)v96_merge((unsigned)x.arg,&f);
                if(!a.known||a.value)v96_merge(j+1,&f);
            }else if(a.known){
                /* Only a completely known expression can be removed:
                 * READ is unknown, MOD by zero is unknown; no memory
                 * or calls are accepted. All prior statements remain. */
                for(unsigned k=stmt;k<j;k++)v96_ws[k].drop=1;
                if(a.value)v96_ws[j].drop=1;else v96_ws[j].replace=2;
                (*branches)++;
                if(v99_cfg_auto&&v96_ws[j].in_loop)v99_loop_branches++;
            }
            return;
        default:fail("V96 unsupported operation");
        }
    }
    if(d)fail("V96 block stack invariant");
    if(!final&&end<ni&&ir[end-1].op!=EXIT)v96_merge(end,&f);
}
static void v96_cfg(void){
    if(!cfg_v96||!optimize||narr||nfunc)return;
    unsigned control=0;
    for(size_t j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP)control++;
    if(!control)return;
    v96_ws=firin_workspace_new(ni+1,sizeof(*v96_ws));
    if(!v96_ws)fail("V96 workspace allocation failed");
    if(v99_cfg_auto){
        /* Difference array gives linear-time conservative membership in
         * any source backedge interval; do not select acyclic joins. */
        int active=0;
        for(unsigned j=0;j<ni;j++)if(ir[j].op==JMP&&ir[j].arg<=j){
            v96_ws[ir[j].arg].delta++;v96_ws[j+1].delta--;
        }
        for(unsigned j=0;j<ni;j++){active+=v96_ws[j].delta;v96_ws[j].in_loop=active>0;}
        v99_loop_branches=0;
    }
    v96_head=v96_tail=v96_updates=0;v96_ws[0].leader=1;
    if(prefix<ni)v96_ws[prefix].leader=1;
    for(unsigned j=0;j<ni;j++)if(ir[j].op==JZ||ir[j].op==JMP){
        v96_ws[ir[j].arg].leader=1;if(j+1<ni)v96_ws[j+1].leader=1;
    }
    unsigned blocks=0,last=0;
    for(unsigned j=0;j<ni;j++)if(v96_ws[j].leader){
        if(j)v96_ws[last].end=j;
        last=j;blocks++;
    }
    v96_ws[last].end=(unsigned)ni;
    V96Facts initial={{0},0};v96_merge(0,&initial);
    unsigned branches=0,loads=0;
    while(v96_head!=v96_tail){
        unsigned at=v96_ws[v96_head].queue;v96_head=(v96_head+1)%(ni+1);v96_ws[at].queued=0;
        v96_walk(at,0,&branches,&loads);
        if(v96_updates>blocks*(VMAX+1u))fail("V96 lattice convergence invariant");
    }
    /* Infinite paths are legal; retain original IR if the required final
     * exit is unreachable. Never rewrite the declaration prefix. */
    if(!v96_ws[last].reach){
        if(cfg_v96_stats)fprintf(stderr,"V96_CFG accepted=0 reason=unreachable_exit blocks=%u updates=%u\n",blocks,v96_updates);
        v96_release();return;
    }
    unsigned dead=0,live=0;
    for(unsigned j=0;j<ni;j++)if(v96_ws[j].leader){
        if(v96_ws[j].reach){live++;v96_walk(j,1,&branches,&loads);}
        else {dead++;for(unsigned k=j;k<v96_ws[j].end;k++)v96_ws[k].drop=1;}
    }
    if(v99_cfg_auto&&(!v99_loop_branches||!dead)){
        if(auto_v99_stats)fprintf(stderr,"V99_CFG accepted=0 loop_branches=%u dead=%u\n",v99_loop_branches,dead);
        v96_release();return;
    }
    unsigned out=0,removed=0;
    for(unsigned j=0;j<ni;j++){
        v96_ws[j].map=out;
        if(v96_ws[j].drop){if(j<prefix)fail("V96 prefix custody");removed++;continue;}
        Ins x=ir[j];
        if(v96_ws[j].replace==1)x=(Ins){ICON,v96_ws[j].literal,x.span};
        if(v96_ws[j].replace==2)x.op=JMP;
        v96_ws[out++].output=x;
    }
    v96_ws[ni].map=out;
    for(unsigned j=0;j<out;j++)if(v96_ws[j].output.op==JMP||v96_ws[j].output.op==JZ){
        unsigned target=v96_ws[v96_ws[j].output.arg].map;
        if(target>=out)fail("V96 remap invariant");
        v96_ws[j].output.arg=target;
    }
    if(v96_ws[prefix].map!=prefix)fail("V96 prefix remap invariant");
    for(unsigned j=0;j<out;j++)ir[j]=v96_ws[j].output;
    v96_release();ni=out;verify_body(0,0,0,local_types,U64);
    if(v99_cfg_auto){v99_cfg_removed=removed;if(auto_v99_stats)fprintf(stderr,"V99_CFG accepted=1 loop_branches=%u dead=%u removed=%u\n",v99_loop_branches,dead,removed);}
    if(cfg_v96_stats)fprintf(stderr,"V96_CFG accepted=1 blocks=%u reachable=%u dead=%u branches=%u loads=%u removed=%u updates=%u\n",
        blocks,live,dead,branches,loads,removed,v96_updates);
}
/* V99 conservative portfolio. Existing explicit choices are not
 * silently replaced; default without --auto-v99 stays byte-identical.
 * V92/V95/V98 remain explicit experiments. V93 policy unchanged.
 * Preserve V89 auto behavior for unqualified programs. */
/* V109 opts into the accepted V101-107 portfolio or isolated shift
 * backend. Explicit positive backend choices always win; disabled
 * optimization/direct/strength flags cannot be silently overridden.
 * No default change, no measured-profile override, no V92/95/98. */
static void v109_policy(void){
    if(!auto_v109||!optimize||!direct_regs||!strength_reduce)return;
    if(auto_v99||auto_v89||auto_math||ssa_native||ssa_cost||measured_active||
       micro_start||poly_block||matrix_jump||affine_power||affine_fusion||
       alloc_v91||sched_v92||super_v95||eq_v98||cfg_v96||ipa_v97||
       simd_v93||fuse_v94||startup_v107||gf2_v108||mul_policy||
       dump_ssa||dump_liveness||dump_allocation){
        v109_explicit=1;return;
    }
    v109_active=1;
    if(v108_shift_seen){gf2_v108=1;return;}
    adaptive_v106=compress_v105=power_v104=chain_v103=phase_v102=recurrence_v101=1;
    auto_v99=matrix_jump=matrix_budget=matrix_compact=1;
    startup_v107=1;
}
static void v99_policy(void){
    if(!auto_v99||!optimize||!direct_regs)return;
    auto_v89=1;auto_math=1;
    if(measured_active||ssa_native||ssa_cost||micro_start||poly_block||
       sched_v92||super_v95||eq_v98||!strength_reduce||!common_expr){
        if(auto_v99_stats)fprintf(stderr,"V99_POLICY legacy_or_explicit\n");
        return;
    }
    v99_alloc_auto=1;
    if(nfunc&&inline_calls&&!ipa_v97){ipa_v97=1;v99_ipa_auto=1;}
    if(!nfunc&&narr&&vectorize&&!fuse_v94){fuse_v94=1;v99_fuse_auto=1;}
    if(!nfunc&&!narr&&!cfg_v96){
        for(size_t j=prefix;j<ni;j++)if(ir[j].op==JMP&&ir[j].arg<=j){
            cfg_v96=1;v99_cfg_auto=1;break;
        }
    }
    if(auto_v99_stats)fprintf(stderr,"V99_POLICY ipa=%d cfg=%d fusion=%d scheduler=0 super=0 equality=0\n",v99_ipa_auto,v99_cfg_auto,v99_fuse_auto);
}
/* V107 straight-line native entry. No SSA/profile override. All
 * supported operations are total u64 arithmetic, exact I/O order
 * and one syscall per source READ/WRITE. Constant-only output may
 * reference immutable bytes directly, without a scratch frame.
 * No libc, ELF metadata change, batching, retry, or timer shortcut.
 * RDX count and RSI pointer survive syscalls; expression registers
 * RAX/RCX/RDI/R11 do not span any syscall. */
typedef struct {unsigned io,reads,writes,dynamic,folds,arithmetic;} V107Plan;
static int v107_plan(V107Plan *p){
    if(!startup_v107||!optimize||!direct_regs||!io_fast||!const_fold||
       !strength_reduce||!dead_stores||bench_kernel||narr||nfunc||ni>512||
       ssa_native||ssa_cost||measured_active||poly_block||super_v95||eq_v98||
       sched_v92||alloc_v91||mul_policy)return 0;
    MicroValue env[VMAX]={0},st[4];unsigned d=0;
    for(size_t k=0;k<nv;k++)if(local_types[k]!=U64)return 0;
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        if(x.op==ICON||x.op==LOAD){
            if(d==4)return 0;
            st[d++]=x.op==ICON?(MicroValue){x.arg,1}:env[x.arg];
        }else if(x.op==READ){
            if(d)return 0;
            st[d++]=(MicroValue){0,0};p->reads++;p->io++;
        }else if(direct_binary(x)){
            if(d<2||++p->arithmetic>8)return 0;
            MicroValue b=st[--d],*a=&st[d-1];
            if(a->known&&b.known){
                uint64_t v=a->value;
                a->value=x.op==ADD?v+b.value:x.op==SUB?v-b.value:x.op==MUL?v*b.value:v^b.value;
                p->folds++;
            }else a->known=0;
        }else if(x.op==STORE||x.op==WRITE||x.op==EXIT){
            if(d!=1)return 0;
            MicroValue a=st[--d];
            if(x.op==STORE)env[x.arg]=a;
            if(x.op==WRITE){p->writes++;p->io++;p->dynamic+=!a.known;}
            if(x.op==EXIT&&j+1!=ni)return 0;
        }else return 0;
    }
    return !d&&ni&&ir[ni-1].op==EXIT;
}
static void v107_exit(unsigned known,uint64_t value){
    if(!known)OP(0x89,0xc7); /* exit consumes low 32 bits */
    else if(!value)OP(0x31,0xff);
    else constant(7,(uint32_t)value);
    constant(0,60);OP(0x0f,0x05);
}
static int v107_generate(void){
    V107Plan plan={0};
    if(!v107_plan(&plan)){
        if(startup_v107_stats)fprintf(stderr,"V107_START accepted=0\n");
        return 0;
    }
    /* Keep the established mathematical portfolio ahead of micro
     * lowering for an eligible eight-operation polynomial. */
    if(auto_v89&&plan.arithmetic>=8){
        int old_block=poly_block,old_probe=poly_probe;
        poly_block=1;poly_probe=1;
        size_t candidate=polynomial_block(prefix);
        poly_block=old_block;poly_probe=old_probe;
        if(candidate){
            if(startup_v107_stats)fprintf(stderr,"V107_START accepted=0 reason=polynomial\n");
            return 0;
        }
    }
    unsigned frame=plan.reads||plan.dynamic,d=0,unique=0,fixes=0;
    uint64_t literals[512];unsigned literal_ids[512];size_t literal_sites[512],literal_offsets[512];
    MicroValue env[VMAX]={0},st[4];
    if(frame){
        /* Freestanding Linux x86-64 entry: argc occupies the first
         * writable eight bytes at RSP. V107 accepts no calls, arrays,
         * argv/auxv access or stack consumers. Never used in timed code.
         * Reuse that dead word; preserve each syscall/return check. */
        if(v129_entry_stack){OP(0x48,0x89,0xe6);v129_entry_stack_sites++;}
        else{OP(0x50,0x48,0x89,0xe6);}
    }
    if(plan.io)constant(2,8);
    for(size_t j=0;j<ni;j++){
        Ins x=ir[j];
        switch(x.op){
        case ICON:st[d++]=(MicroValue){x.arg,1};break;
        case LOAD:
            st[d]=env[x.arg];if(!st[d].known)mov(micro_regs[d],locals[x.arg]);d++;break;
        case READ:
            micro_io(0);stackmem(0x8b,0,0);st[d++]=(MicroValue){0,0};break;
        case ADD:case SUB:case MUL:case XOR:{
            MicroValue *a=&st[d-2],b=st[d-1];unsigned l=micro_regs[d-2],r=micro_regs[d-1];
            if(a->known&&b.known){
                uint64_t v=a->value;
                a->value=x.op==ADD?v+b.value:x.op==SUB?v-b.value:x.op==MUL?v*b.value:v^b.value;
            }else{
                micro_materialize(*a,l);
                /* Avoid legacy strength reducers that can consume RDX
                 * or a live expression register. Only exact immediates. */
                if(b.known&&short_imm(b.value)){
                    if(x.op==MUL){
                        rex(l,l);int small=b.value<=127||b.value>=UINT64_MAX-126;
                        emit(small?0x6b:0x69);emit(0xc0|((l&7)<<3)|(l&7));imm(b.value,small?1:4);
                    }else if(b.value)small_imm(l,x.op==ADD?0:x.op==SUB?5:6,b.value);
                }else{micro_materialize(b,r);pure_reg(x,l,r);}
                *a=(MicroValue){0,0};
            }
            d--;break;
        }
        case STORE:
            env[x.arg]=st[--d];if(!env[x.arg].known)mov(locals[x.arg],0);break;
        case WRITE:{
            MicroValue a=st[--d];
            if(frame){micro_materialize(a,0);stackmem(0x89,0,0);}
            else {
                if(!a.known)fail("V107 constant output invariant");
                unsigned k=0;while(k<unique&&literals[k]!=a.value)k++;
                if(k==unique)literals[unique++]=a.value;
                OP(0x48,0x8d,0x35);literal_sites[fixes]=n;literal_ids[fixes++]=k;imm(0,4);
            }
            micro_io(1);break;
        }
        case EXIT:{MicroValue a=st[--d];v107_exit(a.known,a.value);break;}
        default:fail("V107 verified instruction invariant");
        }
    }
    if(nio_fail){
        size_t cold=n;v107_exit(1,74);
        for(size_t j=0;j<nio_fail;j++)patch_near(io_fail_sites[j],cold);
    }
    for(unsigned k=0;k<unique;k++){literal_offsets[k]=n;imm(literals[k],8);}
    for(unsigned k=0;k<fixes;k++)patch_near(literal_sites[k],literal_offsets[literal_ids[k]]);
    if(startup_v107_stats)fprintf(stderr,"V107_START accepted=1 frame=%u reads=%u writes=%u dynamic=%u folded=%u literals=%u code=%zu\n",frame?8u:0u,plan.reads,plan.writes,plan.dynamic,plan.folds,unique,n);
    return 1;
}
#include "../firin-bootstrap-b01/stack_locals.h"
static void generate(void){
    if(FIRIN_LOCAL_LIMIT>9){generate_stack_module();return;}
    /* Before policy changes ssa_native, recognize only a whole pure parity
     * body. Leave explicit SSA and all unmatched programs untouched. */
    int parity_body=v127_preflight();
    if(!parity_body){
        if(v107_generate())return;
        auto_v89_policy();
        if(micro_generate())return;
        auto_math_policy();
        if(native_ssa_generate())return;
    }
    /* Verified literal-only exit has no memory, input, output or calls.
     * ELF headers and NX stack metadata remain unchanged. */
    if(optimize&&io_fast&&!bench_kernel&&!narr&&!nfunc&&ni==2&&prefix==0&&
       ir[0].op==ICON&&ir[1].op==EXIT){
        constant(7,ir[0].arg);constant(0,60);OP(0x0f,0x05);return;
    }
    mark_calls(main_ir,ni);
    plan_virtual_array();plan_timer();
    if(optimize&&vectorize&&avx2&&pair_simd&&pair_avx2){
        pair_probe_only=1;
        for(size_t i=prefix;i<ni;i++)if(pair_progression_loop(i,0)){pair_avx2_main=1;break;}
        pair_probe_only=0;
    }
    timer_base=feature_offset()+((optimize&&narr)?8+(compose_arrays?CSLOTS*8:0):pair_avx2_main?8:0);
    /* Reserve a distinct slot after arrays and existing feature
     * storage, before timer storage. No cache allocation unless
     * the exact canonical matcher finds at least one eligible loop. */
    if(v115_cache&&v109_active&&v108_enabled&&v112_pclmul&&!v111_window&&!v113_adaptive&&!v114_general){
        for(size_t j=prefix;j<ni;j++){
            uint64_t a,b,c;
            if(v115_match(j,&a,&b,&c)){v115_active=1;break;}
        }
    }
    if(v115_active){v115_slot=timer_base;timer_base+=8;}
    if(v116_gf2_near>=11&&v109_active&&v108_enabled&&!v111_window&&!v112_pclmul&&!v113_adaptive&&!v114_general){
        for(size_t j=prefix;j<ni;j++){uint64_t a,b,c;if(v115_match(j,&a,&b,&c)){v116_field_active=1;break;}}
    }
    if(v116_field_active){v116_field_slot=timer_base;timer_base+=8;}
    OP(0x48,0x81,0xec);imm(timer_base+(bench_kernel?24:0),4);
    if(v115_active){constant(0,0);stackmem(0x89,0,v115_slot);}
    if(v116_field_active){constant(0,0);stackmem(0x89,0,v116_field_slot);}
    if(bench_tsc)tsc_require();
    if(optimize&&vectorize&&avx2&&((narr&&!virtual_main)||pair_avx2_main))detect_avx2();
    if(elements&&!virtual_main){OP(0x48,0x8d,0xbc,0x24);imm(FRAME,4);constant(0,0);constant(1,elements);OP(0xfc,0xf3,0x48,0xab);}
    prepare_pool();generate_body(0);
    for(size_t f=0;f<nfunc;f++){
        if(optimize&&!used[f])continue;
        Function *fn=&funcs[f];fn->entry=n;ir=fn->body;ni=fn->count;nv=fn->nlocals;prefix=fn->prefix;
        OP(0x48,0x81,0xec);imm(CALLEE_FRAME,4);
        prepare_pool();
        for(size_t j=0;j<nv+np;j++)stackmem(0x89,locals[j],560+j*8);
        for(size_t j=0;j<fn->argc;j++)stackmem(0x8b,locals[j],CALLEE_FRAME+8+ARG_BASE+j*8);
        generate_body(1);
        if(simple_leaf(fn)){fn->fast_entry=n;pure_reg(fn->body[2],0,1);emit(0xc3);}
        else if(return_leaf(fn)){fn->fast_entry=n;
            /* Fast entry has no frame/prologue: never rely on callee pool. */
            np=0;emit_return_leaf(fn);emit(0xc3);
        }
    }
    if(nio_fail){
        size_t cold=n;constant(0,60);constant(7,74);OP(0x0f,0x05);
        for(size_t j=0;j<nio_fail;j++){
            patch_near(io_fail_sites[j],cold);
        }
    }
    for(size_t i=0;i<ncalls;i++){if(calls[i].target>=nfunc)fail("call fixup target");patch_near(calls[i].at,calls[i].fast?funcs[calls[i].target].fast_entry:funcs[calls[i].target].entry);}
}
static void header(void){uint64_t base=0x400000,size=HDR+n;memcpy(elf,"\177ELF",4);elf[4]=2;elf[5]=1;elf[6]=1;le(elf+16,2,2);le(elf+18,62,2);le(elf+20,1,4);le(elf+24,base+HDR,8);le(elf+32,64,8);le(elf+52,64,2);le(elf+54,56,2);le(elf+56,2,2);
    le(elf+64,1,4);le(elf+68,5,4);le(elf+80,base,8);le(elf+88,base,8);le(elf+96,size,8);le(elf+104,size,8);le(elf+112,4096,8);
    le(elf+120,0x6474e551,4);le(elf+124,6,4);le(elf+168,16,8); /* PT_GNU_STACK RW, not executable */
}
/* Bounded positive thresholds, safe signed-32-bit compare immediates. */
static uint64_t pair_threshold(const char *s,uint64_t minimum){
    uint64_t v=0;
    if(!*s)fail("empty SIMD threshold");
    while(*s){
        if(*s<'0'||*s>'9')fail("invalid SIMD threshold");
        v=v*10+(unsigned)(*s++-'0');
        if(v>1048576)fail("SIMD threshold too large");
    }
    if(v<minimum)fail("SIMD threshold too small");
    return v;
}
int main(int argc,char **argv){
    if(argc<4||strcmp(argv[2],"-o")){fprintf(stderr,"usage: firin-v116 INPUT.stc -o OUTPUT [--no-opt|--no-inline|--no-vector|--sse2|--avx2|--no-compose|--no-reduce|--no-init-fold|--no-virtual-array|--no-dce|--no-const-fold|--no-const-call|--no-reg-direct|--no-mem-opt|--bench-kernel|--bench-tsc|--no-strength|--no-licm|--no-cse|--no-schedule|--no-super|--no-stream-live|--no-pair-loop|--no-rotate-loop|--no-repeated-loop|--no-pair-simd|--no-pair-avx2|--no-pair-avx512|--pair-sse2-min=N|--pair-avx2-min=N|--pair-avx512-min=N|--no-dependency-loop|--no-pair-closed|--no-super-lea|--no-register-chain|--no-array-reuse|--no-recurrence-window|--no-recurrence-even|--no-odd-affine|--no-pair-floor|--no-hash-loop|--no-io-fast|--mul-policy=legacy|--mul-policy=shift|--mul-policy=imul|--no-regression-fix|--dump-ssa|--dump-liveness|--dump-allocation|--ssa-native|--ssa-schedule|--ssa-schedule-stats|--ssa-memory|--no-ssa-forward|--ssa-memory-stats|--no-invariant-cell|--no-dynamic-reduce-simd|--super-parallel|--small-state|--magic-rem|--runtime-rem|--range-rem|--affine-fusion|--ssa-reuse|--ssa-reuse-stats|--ssa-identity|--ssa-identity-stats|--ssa-cost=generic|--ssa-cost=intel|--ssa-cost=amd|--ssa-cost-stats|--auto-math|--auto-target=generic|--auto-target=intel|--auto-target=amd|--auto-math-stats|--affine-power|--ssa-virtual|--ssa-virtual-stats|--virtual-stable|--virtual-stable-stats|--auto-safe|--auto-safe-stats|--poly-block|--poly-stats|--matrix-jump|--matrix-budget|--matrix-compact|--auto-v89|--auto-v89-stats|--alloc-v91|--alloc-v91-stats|--sched-v92|--sched-v92-stats|--simd-v93|--simd-v93-stats|--fuse-v94|--fuse-v94-stats|--super-v95|--super-v95-stats|--cfg-v96|--cfg-v96-stats|--ipa-v97|--ipa-v97-stats|--eq-v98|--eq-v98-stats|--auto-v99|--auto-v99-stats|--recurrence-v101|--recurrence-v101-stats|--phase-v102|--phase-v102-stats|--chain-v103|--chain-v103-stats|--power-v104|--power-v104-stats|--compress-v105|--compress-v105-stats|--adaptive-v106|--adaptive-v106-stats|--startup-v107|--startup-v107-stats|--gf2-v108|--gf2-v108-stats|--auto-v109|--auto-v109-stats|--affine-array-v118|--affine-array-v118-stats|--gf2-window-v111=2|--gf2-window-v111=4|--gf2-window-v111-stats|--gf2-pclmul-v112|--gf2-pclmul-v112-mask|--gf2-pclmul-v112-stats|--gf2-adaptive-v113|--gf2-adaptive-v113-stats|--gf2-general-v114|--gf2-general-v114-stats|--gf2-cache-v115|--gf2-cache-v115-mask|--gf2-cache-v115-stats|--gf2-near-v116|--gf2-near-shared-v116|--gf2-near-cmov-v116|--gf2-near-window-v116|--gf2-near-compact4-v116|--gf2-near-compact4-window-v116|--gf2-near-compact8-v116|--gf2-near-unroll4-v116|--gf2-near-unroll8-v116|--gf2-field4-v116|--gf2-field8-v116|--gf2-field8-mask-v116|--gf2-field-v116-stats|--gf2-near-v116-stats|--gf2-fuse-v116|--gf2-fuse-wide-v116|--gf2-fuse-group-v116|--gf2-fuse-sparse-v116|--gf2-fuse-v116-stats|--floor-v116|--floor-v116-reduce|--floor-v116-shrd|--floor-v116-branchless|--floor-v116-branchless-reduce|--floor-v116-q1-a|--floor-v116-q1-ab|--floor-v116-period|--floor-v116-period-odd|--floor-v116-period8|--floor-v116-period16|--floor-v116-period-adapt8|--floor-v116-period-adapt12|--floor-v116-period-cost12|--floor-v117-reverse|--floor-v117-reverse-exact12|--floor-v117-exact12|--floor-v116-stats|--v93-sse2-min=N|--v93-avx2-min=N|--v93-avx512-min=N|--cost-profile=PATH|--matrix-stats|--micro-start|--micro-stats|--bench-ssa-tsc]...\n");return 1;}
    if(FIRIN_LOCAL_LIMIT>9&&(argc!=5||(strcmp(argv[4],"--no-opt")&&strcmp(argv[4],"--wide-reg-cache")&&strcmp(argv[4],"--wide-live-alloc"))))fail("wide locals require --no-opt only or --wide-reg-cache or --wide-live-alloc");
    for(int j=4;j<argc;j++){
        if(!strcmp(argv[j],"--no-opt"))optimize=0;
        else if(!strcmp(argv[j],"--wide-reg-cache")){if(FIRIN_LOCAL_LIMIT<=9)fail("wide register cache requires experimental locals");wide_reg_cache=1;optimize=0;}
        else if(!strcmp(argv[j],"--wide-live-alloc")){if(FIRIN_LOCAL_LIMIT<=9)fail("wide live allocation requires experimental locals");wide_reg_cache=wide_live_alloc=1;optimize=0;}
        else if(!strcmp(argv[j],"--no-inline"))inline_calls=0;
        else if(!strcmp(argv[j],"--no-vector"))vectorize=0;
        else if(!strcmp(argv[j],"--sse2"))avx2=0;
        else if(!strcmp(argv[j],"--avx2"))avx512=0;
        else if(!strcmp(argv[j],"--no-compose"))compose_arrays=0;
        else if(!strcmp(argv[j],"--no-reduce"))reduce_compose=0;
        else if(!strcmp(argv[j],"--no-init-fold"))fold_init=0;
        else if(!strcmp(argv[j],"--no-virtual-array"))virtual_arrays=0;
        else if(!strcmp(argv[j],"--no-dce"))dead_stores=0;
        else if(!strcmp(argv[j],"--no-const-fold"))const_fold=0;
        else if(!strcmp(argv[j],"--no-const-call"))const_calls=0;
        else if(!strcmp(argv[j],"--no-reg-direct"))direct_regs=0;
        else if(!strcmp(argv[j],"--no-mem-opt"))compact_mem=0;
        else if(!strcmp(argv[j],"--bench-kernel"))bench_kernel=1;
        else if(!strcmp(argv[j],"--bench-tsc")){bench_kernel=1;bench_tsc=1;}
        else if(!strcmp(argv[j],"--bench-ssa-tsc")){bench_kernel=1;bench_tsc=1;bench_ssa_tsc=1;}
        else if(!strcmp(argv[j],"--no-strength"))strength_reduce=0;
        else if(!strcmp(argv[j],"--no-licm"))hoist_invariants=0;
        else if(!strcmp(argv[j],"--no-cse"))common_expr=0;
        else if(!strcmp(argv[j],"--no-schedule"))schedule_pairs=0;
        else if(!strcmp(argv[j],"--no-super"))super_opt=0;
        else if(!strcmp(argv[j],"--no-stream-live"))stream_live=0;
        else if(!strcmp(argv[j],"--no-pair-loop"))pair_loop_opt=0;
        else if(!strcmp(argv[j],"--no-rotate-loop"))rotate_loop_opt=0;
        else if(!strcmp(argv[j],"--no-repeated-loop"))repeated_loop_opt=0;
        else if(!strcmp(argv[j],"--no-pair-simd"))pair_simd=0;
        else if(!strcmp(argv[j],"--no-pair-avx2"))pair_avx2=0;
        else if(!strcmp(argv[j],"--no-pair-avx512"))pair_avx512=0;
        else if(!strcmp(argv[j],"--no-dependency-loop"))dependency_loop=0;
        else if(!strcmp(argv[j],"--no-pair-closed"))pair_closed=0;
        else if(!strcmp(argv[j],"--no-super-lea"))super_lea=0;
        else if(!strcmp(argv[j],"--no-register-chain"))register_chain=0;
        else if(!strcmp(argv[j],"--no-array-reuse"))array_reuse=0;
        else if(!strcmp(argv[j],"--no-recurrence-window"))recurrence_window=0;
        else if(!strcmp(argv[j],"--no-recurrence-even"))recurrence_even=0;
        else if(!strcmp(argv[j],"--no-odd-affine"))odd_affine=0;
        else if(!strcmp(argv[j],"--no-pair-floor"))pair_floor=0;
        else if(!strcmp(argv[j],"--no-hash-loop"))hash_loop=0;
        else if(!strcmp(argv[j],"--no-io-fast"))io_fast=0;
        else if(!strcmp(argv[j],"--mul-policy=legacy"))mul_policy=0;
        else if(!strcmp(argv[j],"--mul-policy=shift"))mul_policy=1;
        else if(!strcmp(argv[j],"--mul-policy=imul"))mul_policy=2;
        else if(!strcmp(argv[j],"--no-regression-fix"))regression_fix=0;
        else if(!strcmp(argv[j],"--dump-ssa"))dump_ssa=1;
        else if(!strcmp(argv[j],"--dump-liveness")){dump_ssa=1;dump_liveness=1;}
        else if(!strcmp(argv[j],"--dump-allocation")){dump_ssa=1;dump_liveness=1;dump_allocation=1;}
        else if(!strcmp(argv[j],"--ssa-native"))ssa_native=1;
        else if(!strcmp(argv[j],"--ssa-schedule")){ssa_native=1;ssa_schedule=1;}
        else if(!strcmp(argv[j],"--ssa-schedule-stats"))ssa_schedule_stats=1;
        else if(!strcmp(argv[j],"--ssa-memory")){ssa_native=1;ssa_memory=1;}
        else if(!strcmp(argv[j],"--no-ssa-forward"))ssa_forward=0;
        else if(!strcmp(argv[j],"--ssa-memory-stats"))ssa_memory_stats=1;
        else if(!strcmp(argv[j],"--no-invariant-cell"))invariant_cell=0;
        else if(!strcmp(argv[j],"--no-dynamic-reduce-simd"))dynamic_reduce_simd=0;
        else if(!strcmp(argv[j],"--super-parallel"))super_parallel=1;
        else if(!strcmp(argv[j],"--small-state"))small_state=1;
        else if(!strcmp(argv[j],"--magic-rem"))magic_rem=1;
        else if(!strcmp(argv[j],"--runtime-rem"))runtime_rem=1;
        else if(!strcmp(argv[j],"--range-rem")){runtime_rem=1;range_rem=1;}
        else if(!strcmp(argv[j],"--affine-fusion"))affine_fusion=1;
        else if(!strcmp(argv[j],"--ssa-reuse")){ssa_native=1;ssa_reuse=1;}
        else if(!strcmp(argv[j],"--ssa-reuse-stats"))ssa_reuse_stats=1;
        else if(!strcmp(argv[j],"--ssa-identity")){ssa_native=1;ssa_reuse=1;ssa_identity=1;}
        else if(!strcmp(argv[j],"--ssa-identity-stats"))ssa_identity_stats=1;
        else if(!strcmp(argv[j],"--ssa-cost=generic")){ssa_native=1;ssa_cost=1;}
        else if(!strcmp(argv[j],"--ssa-cost=intel")){ssa_native=1;ssa_cost=2;}
        else if(!strcmp(argv[j],"--ssa-cost=amd")){ssa_native=1;ssa_cost=3;}
        else if(!strcmp(argv[j],"--ssa-cost-stats"))ssa_cost_stats=1;
        else if(!strcmp(argv[j],"--auto-math"))auto_math=1;
        else if(!strcmp(argv[j],"--auto-target=generic"))auto_target=1;
        else if(!strcmp(argv[j],"--auto-target=intel"))auto_target=2;
        else if(!strcmp(argv[j],"--auto-target=amd"))auto_target=3;
        else if(!strcmp(argv[j],"--auto-math-stats"))auto_math_stats=1;
        else if(!strcmp(argv[j],"--affine-power"))affine_power=1;
        else if(!strcmp(argv[j],"--ssa-virtual")){ssa_native=1;ssa_memory=1;ssa_virtual=1;}
        else if(!strcmp(argv[j],"--ssa-virtual-stats"))ssa_virtual_stats=1;
        else if(!strcmp(argv[j],"--virtual-stable")){ssa_native=1;ssa_memory=1;ssa_virtual=1;virtual_stable=1;}
        else if(!strcmp(argv[j],"--virtual-stable-stats"))virtual_stable_stats=1;
        else if(!strcmp(argv[j],"--auto-safe")){auto_math=1;auto_safe=1;}
        else if(!strcmp(argv[j],"--auto-safe-stats"))auto_safe_stats=1;
        else if(!strcmp(argv[j],"--poly-block"))poly_block=1;
        else if(!strcmp(argv[j],"--poly-stats"))poly_stats=1;
        else if(!strcmp(argv[j],"--matrix-jump"))matrix_jump=1;
        else if(!strcmp(argv[j],"--matrix-budget")){matrix_jump=1;matrix_budget=1;}
        else if(!strcmp(argv[j],"--matrix-compact")){matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--auto-v89")){auto_v89=1;auto_math=1;}
        else if(!strcmp(argv[j],"--auto-v89-stats"))auto_v89_stats=1;
        else if(!strcmp(argv[j],"--alloc-v91")){alloc_v91=1;ssa_native=1;}
        else if(!strcmp(argv[j],"--alloc-v91-stats"))alloc_v91_stats=1;
        else if(!strcmp(argv[j],"--sched-v92")){sched_v92=1;alloc_v91=1;ssa_native=1;}
        else if(!strcmp(argv[j],"--sched-v92-stats"))sched_v92_stats=1;
        else if(!strcmp(argv[j],"--simd-v93"))simd_v93=1;
        else if(!strcmp(argv[j],"--simd-v93-stats"))simd_v93_stats=1;
        else if(!strcmp(argv[j],"--fuse-v94")){fuse_v94=1;simd_v93=1;}
        else if(!strcmp(argv[j],"--fuse-v94-stats"))fuse_v94_stats=1;
        else if(!strcmp(argv[j],"--super-v95")){super_v95=1;alloc_v91=1;ssa_native=1;}
        else if(!strcmp(argv[j],"--super-v95-stats"))super_v95_stats=1;
        else if(!strcmp(argv[j],"--cfg-v96"))cfg_v96=1;
        else if(!strcmp(argv[j],"--cfg-v96-stats"))cfg_v96_stats=1;
        else if(!strcmp(argv[j],"--ipa-v97"))ipa_v97=1;
        else if(!strcmp(argv[j],"--ipa-v97-stats"))ipa_v97_stats=1;
        else if(!strcmp(argv[j],"--eq-v98"))eq_v98=1;
        else if(!strcmp(argv[j],"--eq-v98-stats"))eq_v98_stats=1;
        else if(!strcmp(argv[j],"--auto-v99"))auto_v99=1;
        else if(!strcmp(argv[j],"--auto-v99-stats"))auto_v99_stats=1;
        else if(!strcmp(argv[j],"--recurrence-v101")){recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--recurrence-v101-stats"))recurrence_v101_stats=1;
        else if(!strcmp(argv[j],"--phase-v102")){phase_v102=1;recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--phase-v102-stats"))phase_v102_stats=1;
        else if(!strcmp(argv[j],"--chain-v103")){chain_v103=1;phase_v102=1;recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--chain-v103-stats"))chain_v103_stats=1;
        else if(!strcmp(argv[j],"--power-v104")){power_v104=1;chain_v103=1;phase_v102=1;recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--power-v104-stats"))power_v104_stats=1;
        else if(!strcmp(argv[j],"--compress-v105")){compress_v105=1;power_v104=1;chain_v103=1;phase_v102=1;recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--compress-v105-stats"))compress_v105_stats=1;
        else if(!strcmp(argv[j],"--adaptive-v106")){adaptive_v106=1;compress_v105=1;power_v104=1;chain_v103=1;phase_v102=1;recurrence_v101=1;auto_v99=1;matrix_jump=1;matrix_budget=1;matrix_compact=1;}
        else if(!strcmp(argv[j],"--adaptive-v106-stats"))adaptive_v106_stats=1;
        else if(!strcmp(argv[j],"--startup-v107"))startup_v107=1;
        else if(!strcmp(argv[j],"--startup-v107-stats"))startup_v107_stats=1;
        else if(!strcmp(argv[j],"--entry-stack-v129"))v129_entry_stack=1;
        else if(!strcmp(argv[j],"--entry-stack-v129-stats"))v129_entry_stack_stats=1;
        else if(!strcmp(argv[j],"--gf2-v108"))gf2_v108=1;
        else if(!strcmp(argv[j],"--gf2-v108-stats"))gf2_v108_stats=1;
        else if(!strcmp(argv[j],"--auto-v109"))auto_v109=1;
        else if(!strcmp(argv[j],"--affine-array-v118"))v118_affine_array=1;
        else if(!strcmp(argv[j],"--affine-array-v118-stats"))v118_affine_stats=1;
        else if(!strcmp(argv[j],"--xor-array-v119"))v119_xor_array=1;
        else if(!strcmp(argv[j],"--xor-array-v119-stats"))v119_xor_stats=1;
        else if(!strcmp(argv[j],"--xor-array-v119-sse2")){v119_xor_array=1;v119_xor_sse2=1;}
        else if(!strcmp(argv[j],"--dual-square-v120"))v120_dual=1;
        else if(!strcmp(argv[j],"--dual-square-v120-stats"))v120_dual_stats=1;
        else if(!strcmp(argv[j],"--virtual-cell-v121"))v121_cell=1;
        else if(!strcmp(argv[j],"--virtual-cell-v121-stats"))v121_cell_stats=1;
        else if(!strcmp(argv[j],"--auto-v109-stats"))auto_v109_stats=1;
        else if(!strcmp(argv[j],"--gf2-window-v111=2")){v111_window=2;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-window-v111=4")){v111_window=4;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-window-v111-stats"))v111_stats=1;
        else if(!strcmp(argv[j],"--gf2-pclmul-v112")){v112_pclmul=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-pclmul-v112-mask")){v112_pclmul=1;v112_mask=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-pclmul-v112-stats"))v112_stats=1;
        else if(!strcmp(argv[j],"--gf2-adaptive-v113")){v113_adaptive=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-adaptive-v113-stats"))v113_stats=1;
        else if(!strcmp(argv[j],"--gf2-general-v114")){v114_general=1;v113_adaptive=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-general-v114-stats"))v114_stats=1;
        else if(!strcmp(argv[j],"--gf2-cache-v115")){v115_cache=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-cache-v115-mask")){v115_cache=1;v115_mask=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-v116")){v116_gf2_near=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-shared-v116")){v116_gf2_near=2;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-cmov-v116")){v116_gf2_near=3;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-window-v116")){v116_gf2_near=4;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-compact4-v116")){v116_gf2_near=5;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-compact4-window-v116")){v116_gf2_near=6;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-compact8-v116")){v116_gf2_near=7;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-unroll4-v116")){v116_gf2_near=8;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-near-unroll8-v116")){v116_gf2_near=9;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-field4-v116")){v116_gf2_near=11;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-field8-v116")){v116_gf2_near=12;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-field8-mask-v116")){v116_gf2_near=13;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-field-gfni-v122")){v116_gf2_near=14;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-field-gfni-v122-mask")){v116_gf2_near=15;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-signed-v123"))v123_signed=1;
        else if(!strcmp(argv[j],"--gf2-signed-v123-stats"))v123_signed_stats=1;
        else if(!strcmp(argv[j],"--mod-cycle-v124"))v124_mod_cycle=1;
        else if(!strcmp(argv[j],"--mod-cycle-v124-stats"))v124_mod_cycle_stats=1;
        else if(!strcmp(argv[j],"--cayley-v125"))v125_cayley=1;
        else if(!strcmp(argv[j],"--cayley-v125-stats"))v125_cayley_stats=1;
        else if(!strcmp(argv[j],"--xor-phase-v126"))v126_xor_phase=1;
        else if(!strcmp(argv[j],"--xor-phase-v126-stats"))v126_xor_phase_stats=1;
        else if(!strcmp(argv[j],"--ssa-parity-v127"))v127_ssa_parity=1;
        else if(!strcmp(argv[j],"--ssa-parity-v127-stats"))v127_ssa_parity_stats=1;
        else if(!strcmp(argv[j],"--gf2-field-v116-stats"))v116_field_stats=1;
        else if(!strcmp(argv[j],"--gf2-fuse-v116")){v116_gf2_fuse=1;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-fuse-wide-v116")){v116_gf2_fuse=2;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-fuse-group-v116")){v116_gf2_fuse=3;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-fuse-sparse-v116")){v116_gf2_fuse=4;auto_v109=1;}
        else if(!strcmp(argv[j],"--gf2-fuse-v116-stats"))v116_gf2_fuse_stats=1;
        else if(!strcmp(argv[j],"--gf2-near-v116-stats"))v116_gf2_stats=1;
        else if(!strcmp(argv[j],"--gf2-cache-v115-stats"))v115_stats=1;
        else if(!strcmp(argv[j],"--floor-v116"))v116_floor=1;
        else if(!strcmp(argv[j],"--floor-v116-reduce"))v116_floor=2;
        else if(!strcmp(argv[j],"--floor-v116-shrd"))v116_floor=3;
        else if(!strcmp(argv[j],"--floor-v116-branchless"))v116_floor=4;
        else if(!strcmp(argv[j],"--floor-v116-branchless-reduce"))v116_floor=5;
        else if(!strcmp(argv[j],"--floor-v116-q1-a"))v116_floor=6;
        else if(!strcmp(argv[j],"--floor-v116-q1-ab"))v116_floor=7;
        else if(!strcmp(argv[j],"--floor-v116-period"))v116_floor=8;
        else if(!strcmp(argv[j],"--floor-v116-period-odd"))v116_floor=9;
        else if(!strcmp(argv[j],"--floor-v116-period8"))v116_floor=10;
        else if(!strcmp(argv[j],"--floor-v116-period16"))v116_floor=11;
        else if(!strcmp(argv[j],"--floor-v116-period-adapt8"))v116_floor=12;
        else if(!strcmp(argv[j],"--floor-v116-period-adapt12")){v116_floor=13;v128_floor_mask=0;}
        else if(!strcmp(argv[j],"--floor-v116-period-adapt12-mask128")){v116_floor=13;v128_floor_mask=1;}
        else if(!strcmp(argv[j],"--floor-v116-period-cost12"))v116_floor=14;
        else if(!strcmp(argv[j],"--floor-v117-reverse"))v116_floor=15;
        else if(!strcmp(argv[j],"--floor-v117-reverse-exact12"))v116_floor=16;
        else if(!strcmp(argv[j],"--floor-v117-exact12"))v116_floor=17;
        else if(!strcmp(argv[j],"--floor-v116-stats"))v116_stats=1;
        else if(!strncmp(argv[j],"--v93-sse2-min=",15))v93_sse_min=pair_threshold(argv[j]+15,2);
        else if(!strncmp(argv[j],"--v93-avx2-min=",15))v93_avx_min=pair_threshold(argv[j]+15,4);
        else if(!strncmp(argv[j],"--v93-avx512-min=",17))v93_zmm_min=pair_threshold(argv[j]+17,8);
        else if(!strncmp(argv[j],"--cost-profile=",15))load_cost_profile(argv[j]+15);
        else if(!strcmp(argv[j],"--matrix-stats"))matrix_stats=1;
        else if(!strcmp(argv[j],"--micro-start"))micro_start=1;
        else if(!strcmp(argv[j],"--micro-stats"))micro_stats=1;
        else if(!strncmp(argv[j],"--pair-sse2-min=",16))pair_sse2_min=pair_threshold(argv[j]+16,1);
        else if(!strncmp(argv[j],"--pair-avx2-min=",16))pair_avx2_min=pair_threshold(argv[j]+16,8);
        else if(!strncmp(argv[j],"--pair-avx512-min=",18))pair_avx512_min=pair_threshold(argv[j]+18,16);
        else fail("unknown option");
    }
    if(measured_active&&!ssa_cost&&!auto_math&&!auto_v99)fail("cost profile requires SSA cost or auto math");
    if(measured_active&&ssa_cost_stats)fprintf(stderr,"V88_COST_PROFILE accepted\n");
    if(pair_sse2_min>pair_avx2_min||pair_avx2_min>pair_avx512_min)fail("unordered SIMD thresholds");
    if(v93_sse_min>v93_avx_min||v93_avx_min>v93_zmm_min)fail("unordered V93 SIMD thresholds");
    FILE *in=fopen(argv[1],"rb");if(!in)fail("cannot open input");
    enum FirinSourceResult source_result=firin_source_read(in,SOURCE_LIMIT,&src,&len);
    int close_result=fclose(in);
    if(source_result==FIRIN_SOURCE_LIMIT)fail("input limit or read error");
    if(source_result==FIRIN_SOURCE_IO||close_result){free(src);fail("input limit or read error");}
    if(source_result==FIRIN_SOURCE_NUL)fail("NUL source");
    if(source_result==FIRIN_SOURCE_OOM)fail("source allocation failed");
    parse();free(src);src=NULL;seal_ir();function_analysis_begin();verify();v109_policy();
    if(v115_cache&&v109_active&&v108_shift_seen&&!v111_window&&!v112_pclmul&&!v113_adaptive&&!v114_general){v112_pclmul=1;v112_mask=v115_mask;}
    else v115_cache=0;
    if(v108_shift_seen){
        if(dump_ssa||dump_liveness||dump_allocation||ssa_native||ssa_cost||measured_active)fail("V108 shifts do not yet support explicit SSA/profile modes");
        v108_enabled=gf2_v108&&optimize&&direct_regs&&strength_reduce;
        optimize=0; /* isolate new shift IR from legacy optimizers */
    }v99_policy();v97_summarize();if(v97_rewritten)verify();inline_ir();verify();v96_cfg();if(dump_ssa)ssa_dump_all();generate();free(calls);calls=NULL;ncalls=call_capacity=0;native_workspace_end();if(v121_cell_stats)fprintf(stderr,"V121_CELL sites=%u\n",v121_cell_sites);if(v120_dual_stats)fprintf(stderr,"V120_DUAL sites=%u\n",v120_dual_sites);if(v119_xor_stats)fprintf(stderr,"V119_XOR sites=%u\n",v119_xor_sites);if(v119_xor_stats&&v119_xor_sse2)fprintf(stderr,"V119_XOR_SSE2 sites=%u\n",v119_xor_sse2_sites);if(v118_affine_stats)fprintf(stderr,"V118_AFFINE sites=%u virtual=%u\n",v118_affine_sites,v118_affine_sites?1u:0u);if(v129_entry_stack_stats)fprintf(stderr,"V129_ENTRY_STACK sites=%u\n",v129_entry_stack_sites);if(v127_ssa_parity_stats)fprintf(stderr,"V127_SSA_PARITY sites=%u removed=%u\n",v127_ssa_sites,v127_ssa_removed);if(v126_xor_phase_stats)fprintf(stderr,"V126_XOR_PHASE sites=%u\n",v126_xor_phase_sites);if(v125_cayley_stats)fprintf(stderr,"V125_CAYLEY sites=%u\n",v125_cayley_sites);if(v124_mod_cycle_stats)fprintf(stderr,"V124_MOD_CYCLE sites=%u\n",v124_mod_cycle_sites);if(v123_signed_stats)fprintf(stderr,"V123_SIGNED sites=%u\n",v123_signed_sites);if(v116_field_stats)fprintf(stderr,"GF2_FIELD sites=%u table_bytes=%u masked=%d\n",v116_field_sites,v116_field_sites?(v116_gf2_near>=14?544u:v116_gf2_near==11?4096u:32768u):0u,v116_field_sites&&(v116_gf2_near==13||v116_gf2_near==15));if(v116_gf2_fuse_stats)fprintf(stderr,"GF2_FUSE groups=%u removed=%u\n",v116_gf2_groups,v116_gf2_fused);if(v116_gf2_stats)fprintf(stderr,"V116_GF2_NEAR sites=%u bytes=%u\n",v116_gf2_sites,v116_gf2_sites?V116_GF2_NEAR_BYTES/(v116_gf2_near==7?8u:(v116_gf2_near==5||v116_gf2_near==6)?4u:1u):0u);if(v116_stats)fprintf(stderr,"V116_REPORT sites=%u\n",v116_sites);if(v115_stats)fprintf(stderr,"V115_REPORT active=%d sites=%u slot_bytes=%u masked=%d\n",v115_active,v115_sites,v115_active?8u:0u,v115_active?v115_mask:0);if(v114_stats)fprintf(stderr,"V114_REPORT loops=%u bytes=%u proofs=%u min_degree=%u max_degree=%u\n",v114_loops,v114_bytes,v114_proofs,v114_loops?v114_min_degree:0,v114_max_degree);if(v113_stats)fprintf(stderr,"V113_REPORT selectors=%u budget_fallback=%u window_bytes=%u\n",v113_selectors,v113_budget_fallback,v111_bytes);if(v112_stats)fprintf(stderr,"V112_REPORT paths=%u bytes=%u masked=%d threshold=8\n",v112_paths,v112_code_bytes,v112_mask);if(v111_stats)fprintf(stderr,"V111_REPORT width=%u tables=%u bytes=%u\n",v111_window,v111_tables,v111_bytes);if(auto_v109_stats)fprintf(stderr,"V109_REPORT active=%d explicit=%d shift=%d gf2_loops=%u sparse_selectors=%u affine_loops=%u phase_loops=%u chains=%u direct=%u scalar=%u table=%u\n",v109_active,v109_explicit,v108_shift_seen,v108_loops,v109_gf2_sparse,v101_loops,v102_phases,v103_groups,v106_direct,v106_scalar,v106_table);if(gf2_v108_stats)fprintf(stderr,"V108_GF2 loops=%u table_bytes=%u emitted_bytes=%u shift_ir=%d\n",v108_loops,v108_table_bytes,v108_emitted,v108_shift_seen);if(adaptive_v106_stats)fprintf(stderr,"V106_REPORT direct=%u scalar=%u table=%u bytes=%u rejected=%u\n",v106_direct,v106_scalar,v106_table,v106_bytes,v106_rejected);if(compress_v105_stats)fprintf(stderr,"V105_REPORT tables=%u bytes=%u old_bytes=%u even=%u fallback=%u\n",v105_tables,v105_bytes,v105_old_bytes,v105_even,v105_fallback);if(power_v104_stats)fprintf(stderr,"V104_REPORT tables=%u table_bytes=%u zero_bias=%u\n",v104_tables,v104_table_bytes,v104_zero_bias);if(chain_v103_stats)fprintf(stderr,"V103_REPORT groups=%u fused=%u\n",v103_groups,v103_fused);if(phase_v102_stats)fprintf(stderr,"V102_PHASE_REPORT loops=%u bytes=%u\n",v102_phases,v102_bytes);if(recurrence_v101_stats)fprintf(stderr,"V101_RECURRENCE loops=%u runtime2=%u closed=%u bytes=%u\n",v101_loops,v101_runtime,v101_closed,v101_bytes);if(auto_v99_stats)fprintf(stderr,"V99_PIPELINE alloc_tried=%u alloc_accepted=%u cfg_removed=%u fusions=%u ipa_rewritten=%u ipa_direct=%u\n",v99_alloc_tried,v99_alloc_accepted,v99_cfg_removed,v99_fusions,v99_ipa_auto?v97_rewritten:0,v99_ipa_auto?v97_direct_calls:0);if(eq_v98_stats)fprintf(stderr,"V98_EQ searches=%u cache_hits=%u emitted=%u baseline_model_bytes=%u emitted_bytes=%u\n",v98_searches,v98_hits,v98_emitted,v98_old_bytes,v98_new_bytes);if(ipa_v97_stats)fprintf(stderr,"V97_IPA proved=%u rewritten=%u removed_ir=%u direct_calls=%u\n",v97_proved,v97_rewritten,v97_saved,v97_direct_calls);header();
    int fd=open(argv[3],O_WRONLY|O_CREAT|O_EXCL,0700);if(fd<0)fail("cannot create new output");FILE *out=fdopen(fd,"wb");if(!out){close(fd);unlink(argv[3]);fail("output stream");}int ok=fwrite(elf,1,HDR,out)==HDR&&fwrite(code,1,n,out)==n;if(fclose(out))ok=0;release_ir();function_analysis_end();free(arrays);arrays=NULL;narr=elements=array_capacity=0;free(code);code=NULL;code_capacity=0;if(!ok){unlink(argv[3]);fail("output write");}return 0;
}
