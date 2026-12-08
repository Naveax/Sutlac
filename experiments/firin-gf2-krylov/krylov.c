/* Research only: compress a fixed 64-bit xorshift linear operator using
 * its degree-64 annihilating polynomial, verified on all basis vectors.
 * No ISA beyond baseline x86-64; no signed overflow or shift by 64. */
#include <stdint.h>
#include <stddef.h>
#define RED UINT64_C(0x013ed4a358913201)
static uint64_t step(uint64_t x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static uint64_t xtime(uint64_t a){return (a<<1)^((0-(a>>63))&RED);}
static uint64_t mul(uint64_t a,uint64_t b){
    uint64_t z=0;
    while(b){if(b&1)z^=a;b>>=1;a=xtime(a);}
    return z;
}
void gf2_poly_table(uint64_t table[64]){
    uint64_t p=2;
    for(unsigned i=0;i<64;i++){table[i]=p;p=mul(p,p);}
}
static uint64_t apply(uint64_t p,uint64_t x){
    uint64_t y=0;while(p){if(p&1)y^=x;p>>=1;x=step(x);}return y;
}
__attribute__((noinline)) uint64_t gf2_poly_jump(const uint64_t *table,uint64_t n,uint64_t x){
    uint64_t p=1;while(n){unsigned i=(unsigned)__builtin_ctzll(n);p=mul(p,table[i]);n&=n-1;}return apply(p,x);
}
__attribute__((noinline)) uint64_t gf2_poly_small(uint64_t n,uint64_t x){
    uint64_t p=1,a=2;while(n){if(n&1)p=mul(p,a);n>>=1;if(n)a=mul(a,a);}return apply(p,x);
}
extern uint64_t gf2_jump(const uint64_t*,uint64_t,uint64_t);
uint64_t gf2_repeat(unsigned mode,const uint64_t *full,const uint64_t *small,uint64_t n,uint64_t x,unsigned reps){
    for(unsigned i=0;i<reps;i++){
        if(mode==0)x=gf2_jump(full,n,x);
        else if(mode==1)x=gf2_poly_jump(small,n,x);
        else if(mode==2)x=gf2_poly_small(n,x);
        else for(uint64_t j=0;j<n;j++)x=step(x);
        x^=UINT64_C(0x9e3779b97f4a7c15);
    }
    return x;
}
