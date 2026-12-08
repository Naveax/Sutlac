/* Fixed xorshift(13,7,17) only. The test derives the exact order
 * 2^64-1 and verifies the annihilator on all basis vectors. */
#include <stdint.h>
#include <stddef.h>
#define RED UINT64_C(0x013ed4a358913201)
static uint64_t forward(uint64_t x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static uint64_t backward(uint64_t x){
    x^=x<<17;x^=x<<34;
    x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;
    x^=x<<13;x^=x<<26;x^=x<<52;return x;
}
static uint64_t mul(uint64_t a,uint64_t b){
    uint64_t z=0;
    while(b){if(b&1)z^=a;b>>=1;a=(a<<1)^((0-(a>>63))&RED);}
    return z;
}
void gf2_inverse_table(uint64_t table[64]){
    /* x * ((x^64+RED-1)/x) = 1 in GF(2)[x]/(x^64+RED). */
    uint64_t p=(UINT64_C(1)<<63)|(RED>>1);
    for(unsigned i=0;i<64;i++){table[i]=p;p=mul(p,p);}
}
extern uint64_t gf2_jump(const uint64_t*,uint64_t,uint64_t);
extern uint64_t gf2_poly_jump(const uint64_t*,uint64_t,uint64_t);
extern uint64_t gf2_hw_jump(const uint64_t*,uint64_t,uint64_t,int,int);
extern uint64_t gf2_hw_repeat(unsigned,const uint64_t*,const uint64_t*,uint64_t,uint64_t,unsigned);
static unsigned pop(uint64_t x){return (unsigned)__builtin_popcountll(x);}
static uint64_t periodic(unsigned mode,const uint64_t *full,const uint64_t *fwd,const uint64_t *inv,uint64_t n,uint64_t x){
    uint64_t back=UINT64_MAX-n;
    if(n<=8){while(n--)x=forward(x);return x;}
    if(back<=4){while(back--)x=backward(x);return x;}
    if(mode==0)return gf2_jump(full,n,x);
    const uint64_t *table=fwd;
    if(pop(back)<pop(n)){table=inv;n=back;}
    if(mode==1)return gf2_poly_jump(table,n,x);
    return gf2_hw_jump(table,n,x,0,0);
}
uint64_t gf2_period_jump(unsigned mode,const uint64_t *full,const uint64_t *fwd,const uint64_t *inv,uint64_t n,uint64_t x){
    return periodic(mode,full,fwd,inv,n,x);
}
uint64_t gf2_period_repeat(unsigned mode,const uint64_t *full,const uint64_t *fwd,const uint64_t *inv,uint64_t n,uint64_t x,unsigned reps){
    if(mode<6)return gf2_hw_repeat(mode,full,fwd,n,x,reps);
    for(unsigned i=0;i<reps;i++)x=periodic(mode-6,full,fwd,inv,n,x)^UINT64_C(0x9e3779b97f4a7c15);
    return x;
}
