/* Explicit immutable dispatch and fixed-exponent preparation.
 * Reuse the already accepted PCLMUL lowering in this translation unit.
 * Do not link pclmul.c separately. Context creation is the only CPUID
 * site in the new API; forced scalar never probes or executes PCLMUL.
 * Context belongs to a single process and assumes a common ISA across
 * its execution CPUs (pin or intersect features on heterogeneous hosts). */
#include "../firin-gf2-pclmul/pclmul.c"
#include <stdlib.h>
#include <stddef.h>
typedef uint64_t (*JumpFn)(const uint64_t*,uint64_t,uint64_t);
typedef uint64_t (*MulFn)(uint64_t,uint64_t);
typedef struct {JumpFn jump;MulFn multiply;int hardware;} Dispatch;
typedef struct {uint64_t exponent,polynomial;unsigned kind;} Prepared;
extern void gf2_poly_table(uint64_t*);
extern void gf2_inverse_table(uint64_t*);
extern uint64_t gf2_period_repeat(unsigned,const uint64_t*,const uint64_t*,const uint64_t*,uint64_t,uint64_t,unsigned);
static uint64_t scalar_mul(uint64_t a,uint64_t b){
    uint64_t z=0;
    while(b){if(b&1)z^=a;b>>=1;a=(a<<1)^((0-(a>>63))&RED);}
    return z;
}
__attribute__((target("pclmul,sse2"))) static uint64_t hardware_mul(uint64_t a,uint64_t b){return mul(a,b);}
Dispatch *gf2_dispatch_create(int force_scalar){
    Dispatch *d=malloc(sizeof(*d));if(!d)return NULL;
    int hw=!force_scalar&&gf2_pclmul_available();
    *d=(Dispatch){hw?jump_fast:gf2_poly_jump,hw?hardware_mul:scalar_mul,hw};
    return d;
}
void gf2_dispatch_destroy(Dispatch *d){free(d);}
int gf2_dispatch_hardware(const Dispatch *d){return d->hardware;}
static uint64_t inverse_step(uint64_t x){
    x^=x<<17;x^=x<<34;
    x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;
    x^=x<<13;x^=x<<26;x^=x<<52;return x;
}
static unsigned pop(uint64_t x){return (unsigned)__builtin_popcountll(x);}
static unsigned shortcut(uint64_t n){return n<=8?1u:UINT64_MAX-n<=4?2u:0u;}
static uint64_t direct(unsigned kind,uint64_t n,uint64_t x){
    if(kind==1){while(n--)x=step(x);}
    else {n=UINT64_MAX-n;while(n--)x=inverse_step(x);}
    return x;
}
static const uint64_t *choose(const uint64_t *fwd,const uint64_t *inv,uint64_t *n){
    uint64_t back=UINT64_MAX-*n;
    if(pop(back)<pop(*n)){*n=back;return inv;}
    return fwd;
}
uint64_t gf2_dispatch_jump(const Dispatch *d,const uint64_t *fwd,const uint64_t *inv,uint64_t n,uint64_t x){
    unsigned kind=shortcut(n);if(kind)return direct(kind,n,x);
    const uint64_t *table=choose(fwd,inv,&n);
    return d->jump(table,n,x);
}
void gf2_dispatch_prepare(const Dispatch *d,const uint64_t *fwd,const uint64_t *inv,uint64_t n,Prepared *out){
    *out=(Prepared){n,1,shortcut(n)};
    if(out->kind)return;
    const uint64_t *table=choose(fwd,inv,&n);uint64_t p=1;
    while(n){unsigned i=(unsigned)__builtin_ctzll(n);p=d->multiply(p,table[i]);n&=n-1;}
    out->polynomial=p;
}
uint64_t gf2_dispatch_apply(const Prepared *p,uint64_t x){
    if(p->kind)return direct(p->kind,p->exponent,x);
    return apply(p->polynomial,x);
}
uint64_t gf2_dispatch_batch(unsigned mode,const Dispatch *d,const uint64_t *full,const uint64_t *fwd,const uint64_t *inv,uint64_t n,uint64_t x,unsigned reps){
    if(mode<9)return gf2_period_repeat(mode,full,fwd,inv,n,x,reps);
    Prepared p;
    if(mode==10)gf2_dispatch_prepare(d,fwd,inv,n,&p);
    for(unsigned i=0;i<reps;i++){
        uint64_t y=mode==9?gf2_dispatch_jump(d,fwd,inv,n,x):gf2_dispatch_apply(&p,x);
        x=y^UINT64_C(0x9e3779b97f4a7c15);
    }
    return x;
}
uint64_t gf2_dispatch_prepared_batch(const Prepared *p,uint64_t x,unsigned reps){
    for(unsigned i=0;i<reps;i++)x=gf2_dispatch_apply(p,x)^UINT64_C(0x9e3779b97f4a7c15);
    return x;
}
uint64_t gf2_dispatch_vary(const Dispatch *d,const uint64_t *fwd,const uint64_t *inv,const uint64_t *ns,unsigned reps,uint64_t x){
    for(unsigned i=0;i<reps;i++)x=gf2_dispatch_jump(d,fwd,inv,ns[i],x)^UINT64_C(0x9e3779b97f4a7c15);
    return x;
}
