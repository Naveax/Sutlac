/* Independent vector linear-map probe; optional ISA under runtime CPU gate. */
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <immintrin.h>
#include <time.h>
typedef uint64_t U;typedef U(*F)(U,U);
static U cols[2][64][64],blocks[2][64][8][8];static int enabled;
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U inv(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
static U apply(const U *m,U x){U y=0;while(x){y^=m[__builtin_ctzll(x)];x&=x-1;}return y;}
int initialize(void){__builtin_cpu_init();enabled=!!(__builtin_cpu_supports("gfni")&&__builtin_cpu_supports("avx512f")&&__builtin_cpu_supports("avx512bw"));for(unsigned d=0;d<2;d++){for(unsigned i=0;i<64;i++)cols[d][0][i]=d?inv(1ull<<i):step(1ull<<i);for(unsigned k=1;k<64;k++)for(unsigned i=0;i<64;i++)cols[d][k][i]=apply(cols[d][k-1],cols[d][k-1][i]);for(unsigned k=0;k<64;k++)for(unsigned c=0;c<8;c++)for(unsigned r=0;r<8;r++){U z=0;for(unsigned i=0;i<8;i++)for(unsigned j=0;j<8;j++)z|=((cols[d][k][8*c+j]>>(8*r+i))&1ull)<<(8*(7-i)+j);blocks[d][k][c][r]=z;}}return enabled;}
__attribute__((target("avx512f,avx512bw,gfni"))) static U vec(const U m[8][8],U x){__m512i a=_mm512_setzero_si512();for(unsigned c=0;c<8;c++){__m512i v=_mm512_set1_epi8((char)(x>>(c*8)));__m512i b=_mm512_loadu_si512((const void*)m[c]);a=_mm512_xor_si512(a,_mm512_gf2p8affine_epi64_epi8(v,b,0));}return (U)_mm_cvtsi128_si64(_mm512_cvtepi64_epi8(a));}
U map_scalar(unsigned d,unsigned k,U x){assert(d<2&&k<64);return apply(cols[d][k],x);}
U map_vector(unsigned d,unsigned k,U x){assert(d<2&&k<64);return enabled?vec(blocks[d][k],x):map_scalar(d,k,x);}
static U run(U n,U x,int vector){if(!x||!n||n==UINT64_MAX)return x;if(n<=16){while(n--)x=step(x);return x;}U back=~n;if(back<=2){while(back--)x=inv(x);return x;}unsigned d=__builtin_popcountll(back)<__builtin_popcountll(n);if(d)n=back;while(n){unsigned k=__builtin_ctzll(n);x=vector?map_vector(d,k,x):map_scalar(d,k,x);n&=n-1;}return x;}
U scalar(U n,U x){return run(n,x,0);}U vector(U n,U x){return run(n,x,1);}
static U ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static F fs[]={scalar,vector};static volatile U sink;
U measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *sum){assert(mode<2&&count&&reps);F f=fs[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U elapsed=ns()-start;sink=z;*sum=z;return elapsed;}
/* Test-only forced fallback. Call outside concurrent execution. */
void disable_vector(void){enabled=0;}
