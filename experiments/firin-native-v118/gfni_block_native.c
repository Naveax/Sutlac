/* R05 diagnostic: actual GFNI block transforms, guarded AVX2 path.
 * Not a FIRIN emitter or frozen benchmark. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <cpuid.h>
#include <immintrin.h>

#define RED UINT64_C(0x013ed4a358913201)
typedef struct { uint64_t m[8][8]; } Blocks;
static uint64_t step(uint64_t x) { x ^= x<<13; x ^= x>>7; return x^(x<<17); }
static uint64_t apply(const uint64_t c[64], uint64_t x) {
    uint64_t r=0;
    while(x) { unsigned i=(unsigned)__builtin_ctzll(x); r^=c[i]; x&=x-1; }
    return r;
}
static void basis(uint64_t enc[64], uint64_t dec[64]) {
    uint64_t p[64]={0}, co[64]={0}, x=1;
    for(unsigned i=0;i<64;i++) {
        dec[i]=x; uint64_t y=x,c=UINT64_C(1)<<i;
        while(y) { unsigned k=(unsigned)__builtin_ctzll(y);
            if(!p[k]) {p[k]=y;co[k]=c;break;} y^=p[k];c^=co[k]; }
        assert(y); x=step(x);
    }
    assert(apply(dec,RED)==x);
    for(unsigned i=0;i<64;i++) {
        uint64_t y=UINT64_C(1)<<i,c=0;
        while(y) {unsigned k=(unsigned)__builtin_ctzll(y);assert(p[k]);y^=p[k];c^=co[k];}
        enc[i]=c; assert(apply(dec,c)==(UINT64_C(1)<<i));
    }
}
static Blocks blockify(const uint64_t c[64]) {
    Blocks b={0};
    for(unsigned j=0;j<8;j++) for(unsigned o=0;o<8;o++)
        for(unsigned r=0;r<8;r++) for(unsigned k=0;k<8;k++)
            b.m[j][o]|=((c[8*j+k]>>(8*o+r))&1)<<(8*(7-r)+k);
    return b;
}
static int have_gfni(void) {
    unsigned a,b,c,d;
    return __get_cpuid_max(0,0)>=7 && __get_cpuid_count(7,0,&a,&b,&c,&d)
        && (c&(1u<<8)) && __builtin_cpu_supports("avx2");
}
__attribute__((target("avx2,gfni"),noinline))
static uint64_t hardware(const Blocks *b,uint64_t x) {
    __m256i lo=_mm256_setzero_si256(),hi=lo;
    for(unsigned j=0;j<8;j++) {
        __m256i v=_mm256_set1_epi8((char)(x&255));x>>=8;
        __m256i a=_mm256_loadu_si256((const __m256i *)&b->m[j][0]);
        __m256i c=_mm256_loadu_si256((const __m256i *)&b->m[j][4]);
        lo=_mm256_xor_si256(lo,_mm256_gf2p8affine_epi64_epi8(v,a,0));
        hi=_mm256_xor_si256(hi,_mm256_gf2p8affine_epi64_epi8(v,c,0));
    }
    uint64_t r[8],out=0;
    _mm256_storeu_si256((__m256i *)r,lo);
    _mm256_storeu_si256((__m256i *)(r+4),hi);
    for(unsigned i=0;i<8;i++)out|=(r[i]&255)<<(8*i);
    return out;
}
static uint64_t dispatch(const Blocks *b,const uint64_t c[64],uint64_t x,int allow,int supported) {
    if(allow&&supported)return hardware(b,x);
    return apply(c,x);
}
int main(void) {
    uint64_t enc[64],dec[64],seed=UINT64_C(0x123456789abcdef);
    basis(enc,dec); Blocks e=blockify(enc),d=blockify(dec);
    int supported=have_gfni(); unsigned checks=0,fallback=0;
    for(unsigned j=0;j<8;j++)for(unsigned v=0;v<256;v++) {
        uint64_t x=(uint64_t)v<<(8*j);
        assert(dispatch(&e,enc,x,0,supported)==apply(enc,x));fallback++;
        assert(dispatch(&d,dec,x,0,supported)==apply(dec,x));fallback++;
        if(supported) {assert(hardware(&e,x)==apply(enc,x));assert(hardware(&d,x)==apply(dec,x));checks+=2;}
    }
    for(unsigned i=0;i<10000;i++) {
        seed=step(seed);uint64_t x=seed;
        assert(dispatch(&d,dec,dispatch(&e,enc,x,0,supported),0,supported)==x);fallback++;
        if(supported) {uint64_t y=dispatch(&e,enc,x,1,supported);
            assert(y==apply(enc,x));assert(dispatch(&d,dec,y,1,supported)==x);
            assert(hardware(&d,x)==apply(dec,x));checks+=3;}
    }
    printf("R05_GFNI_HARDWARE %s %u PASS; masked_fallback %u PASS; table_bytes %zu\n",supported?"AVAILABLE":"UNVERIFIED",checks,fallback,sizeof(Blocks));
    return 0;
}
