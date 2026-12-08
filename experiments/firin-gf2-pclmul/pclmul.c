/* Exact carry-less Barrett reduction modulo x^64+RED.
 * CPUID gate is outside the hot loop. No AVX or OSXSAVE required for
 * legacy SSE2/PCLMULQDQ on the supported Linux x86-64 target. */
#include <stdint.h>
#include <cpuid.h>
#include <wmmintrin.h>
#define RED UINT64_C(0x013ed4a358913201)
#define MU UINT64_C(0x013fd0cd417496dc)
typedef struct {uint64_t lo,hi;} Pair;
int gf2_pclmul_available(void){
    unsigned a,b,c,d;return __get_cpuid(1,&a,&b,&c,&d)&&((c>>1)&1);
}
static uint64_t step(uint64_t x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static uint64_t scalar_reduce(uint64_t hi,uint64_t lo){
    for(unsigned i=64;i-->0;)if(hi>>i&1){
        hi^=UINT64_C(1)<<i;
        lo^=RED<<i;
        if(i)hi^=RED>>(64-i);
    }
    return lo;
}
__attribute__((target("pclmul,sse2"))) static inline Pair clmul(uint64_t a,uint64_t b){
    __m128i x=_mm_clmulepi64_si128(_mm_cvtsi64_si128((long long)a),_mm_cvtsi64_si128((long long)b),0);
    return (Pair){(uint64_t)_mm_cvtsi128_si64(x),(uint64_t)_mm_cvtsi128_si64(_mm_unpackhi_epi64(x,x))};
}
__attribute__((target("pclmul,sse2"))) static inline uint64_t reduce(uint64_t hi,uint64_t lo){
    /* mu = floor(x^128 / (x^64+RED)) = x^64+MU.
     * q1 is 65-bit x>>63, q3=(q1*mu)>>65.
     * Remainder degree <=64, one masked final correction. */
    uint64_t u=(hi<<1)|(lo>>63),b=hi>>63;
    uint64_t q=((clmul(u,MU).hi^u^((0-b)&MU))>>1)|(b<<63);
    Pair t=clmul(q,RED);
    return lo^t.lo^((0-((hi^t.hi^q)&1))&RED);
}
__attribute__((target("pclmul,sse2"))) static inline uint64_t mul(uint64_t a,uint64_t b){
    Pair t=clmul(a,b);return reduce(t.hi,t.lo);
}
uint64_t gf2_reduce_dispatch(uint64_t hi,uint64_t lo){
    if(gf2_pclmul_available())return reduce(hi,lo);
    return scalar_reduce(hi,lo);
}
uint64_t gf2_reduce_scalar(uint64_t hi,uint64_t lo){return scalar_reduce(hi,lo);}
static uint64_t apply(uint64_t p,uint64_t x){
    uint64_t y=0;while(p){if(p&1)y^=x;p>>=1;x=step(x);}return y;
}
__attribute__((target("pclmul,sse2"))) static uint64_t jump_fast(const uint64_t *table,uint64_t n,uint64_t x){
    uint64_t p=1;while(n){unsigned i=(unsigned)__builtin_ctzll(n);p=mul(p,table[i]);n&=n-1;}return apply(p,x);
}
__attribute__((target("pclmul,sse2"))) static uint64_t small_fast(uint64_t n,uint64_t x){
    uint64_t p=1,a=2;while(n){if(n&1)p=mul(p,a);n>>=1;if(n)a=mul(a,a);}return apply(p,x);
}
extern uint64_t gf2_poly_jump(const uint64_t*,uint64_t,uint64_t);
extern uint64_t gf2_poly_small(uint64_t,uint64_t);
extern uint64_t gf2_repeat(unsigned,const uint64_t*,const uint64_t*,uint64_t,uint64_t,unsigned);
uint64_t gf2_hw_jump(const uint64_t *table,uint64_t n,uint64_t x,int small,int force_scalar){
    if(!force_scalar&&gf2_pclmul_available())return small?small_fast(n,x):jump_fast(table,n,x);
    return small?gf2_poly_small(n,x):gf2_poly_jump(table,n,x);
}
uint64_t gf2_hw_repeat(unsigned mode,const uint64_t *full,const uint64_t *table,uint64_t n,uint64_t x,unsigned reps){
    if(mode<4)return gf2_repeat(mode,full,table,n,x,reps);
    if(!gf2_pclmul_available())return gf2_repeat(mode==4?1:2,full,table,n,x,reps);
    for(unsigned i=0;i<reps;i++){
        x=(mode==4?jump_fast(table,n,x):small_fast(n,x))^UINT64_C(0x9e3779b97f4a7c15);
    }
    return x;
}
