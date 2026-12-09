/* R02 standalone research: no compiler or frozen benchmark changes.
 * Run: cc -O2 -std=c11 -Wall -Wextra -Werror xor_progression.c -o xor_progression && ./xor_progression
 * Requires unsigned __int128 and x86-64 SSE2 for the vector candidate. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <emmintrin.h>

typedef unsigned __int128 u128;

static uint64_t reference(uint64_t a, uint64_t b, uint64_t n, uint64_t acc) {
    for (uint64_t i = 0; i < n; ++i) acc ^= a*i+b;
    return acc;
}

/* Parity of sum_{i=0}^{n-1} floor((a*i+b)/m). Quotient contributions
 * are reduced modulo 2 before multiplication; a*n+b fits u128 after
 * normalization because a,b<m<=2^63 and n<=UINT64_MAX. */
static unsigned floor_parity(u128 n, u128 m, u128 a, u128 b) {
    unsigned p = 0;
    for (;;) {
        p ^= (unsigned)((a/m)&1) & (unsigned)((n>>1)&1);
        a %= m;
        p ^= (unsigned)((b/m)&1) & (unsigned)(n&1);
        b %= m;
        u128 y = a*n+b;
        if (y < m) return p;
        n = y/m;
        b = y%m;
        u128 t = m; m = a; a = t;
    }
}

static uint64_t prefix_xor(uint64_t v) {
    switch (v&3) { case 0: return v; case 1: return 1;
        case 2: return v+1; default: return 0; }
}

/* Factor the constant low bits. The reduced odd stride +/-1 has an
 * O(1) solution even across wrap; all other strides use exact parity. */
static uint64_t xor_math(uint64_t a, uint64_t b, uint64_t n, uint64_t acc) {
    if (!n) return acc;
    if (!a) return acc ^ ((n&1)?b:0);
    unsigned s = (unsigned)__builtin_ctzll(a);
    uint64_t mask = UINT64_MAX >> s;
    uint64_t low = b & ~(mask<<s);
    uint64_t x = a>>s, y = b>>s, z = 0;
    if (x == 1 || x == mask) {
        if (x != 1) y = (y-(n-1))&mask;
        /* Whole periods XOR to zero except the one-bit period. */
        if (s == 63) z = ((n>>1)&1)^((n&1)&y);
        else {
            uint64_t end = (y+n-1)&mask;
            z = prefix_xor(end) ^ (y ? prefix_xor(y-1) : 0);
        }
    } else {
        for (unsigned k=0; k<64-s; ++k)
            z |= (uint64_t)floor_parity(n,(u128)1<<k,x,y)<<k;
    }
    return acc ^ (z<<s) ^ ((n&1)?low:0);
}

/* Two SSE2 vectors, four independent values per iteration. x86-64
 * guarantees SSE2. No physical array is allocated. */
static uint64_t xor_vector(uint64_t a, uint64_t b, uint64_t n, uint64_t acc) {
    __m128i p = _mm_set_epi64x((long long)(b+a),(long long)b);
    __m128i q = _mm_set_epi64x((long long)(b+3*a),(long long)(b+2*a));
    __m128i step = _mm_set1_epi64x((long long)(4*a));
    __m128i u = _mm_setzero_si128(), v = u;
    uint64_t blocks = n/4;
    for (uint64_t i=0; i<blocks; ++i) {
        u = _mm_xor_si128(u,p); v = _mm_xor_si128(v,q);
        p = _mm_add_epi64(p,step); q = _mm_add_epi64(q,step);
    }
    u = _mm_xor_si128(u,v);
    uint64_t lanes[2]; _mm_storeu_si128((__m128i_u *)lanes,u);
    acc ^= lanes[0]^lanes[1];
    b += (n&~UINT64_C(3))*a;
    return reference(a,b,n&3,acc);
}

static uint64_t rng = UINT64_C(0x123456789abcdef0);
static uint64_t next(void) { rng^=rng<<13; rng^=rng>>7; rng^=rng<<17; return rng; }
static unsigned long checks;
static void check(uint64_t a,uint64_t b,uint64_t n,uint64_t acc) {
    uint64_t want=reference(a,b,n,acc);
    if (xor_math(a,b,n,acc)!=want || xor_vector(a,b,n,acc)!=want) {
        fprintf(stderr,"mismatch a=%llu b=%llu n=%llu\n",(unsigned long long)a,(unsigned long long)b,(unsigned long long)n); exit(1);
    }
    ++checks;
}
int main(void) {
    for(unsigned a=0;a<32;++a) for(unsigned b=0;b<32;++b)
        for(unsigned n=0;n<65;++n) check(a,b,n,UINT64_MAX);
    for(unsigned s=0;s<64;++s) for(unsigned n=0;n<129;++n) {
        uint64_t a=UINT64_C(1)<<s;
        check(a,UINT64_MAX-5,n,17); check(0-a,UINT64_MAX-5,n,19);
    }
    for(unsigned i=0;i<10000;++i) {
        uint64_t a=next(),b=next(),n=next()%4097,acc=next();
        check(a,b,n,acc);
    }
    /* Huge counts: split invariant, independent of the loop oracle. */
    for(unsigned i=0;i<10000;++i) {
        uint64_t a=next(),b=next(),n=next(),k=n/2,acc=next();
        if(xor_math(a,b,n,acc)!=xor_math(a,b+k*a,n-k,xor_math(a,b,k,acc))) return 2;
        ++checks;
    }
    printf("R02 model %lu cases PASS (not frozen acceptance)\n",checks);
    return 0;
}
