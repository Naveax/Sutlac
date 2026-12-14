#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <immintrin.h>
#include <time.h>
typedef uint64_t U;typedef __uint128_t W;typedef U(*F)(U,U);
static int hw_enabled;
static U p,mu,forward[16][16],reverse[16][16],to[16][16],from[16][16];
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U xt(U a){return (a<<1)^((U)-(a>>63)&p);}
static U mul(U a,U b){U r=0;while(b){r^=a&((U)-(b&1));b>>=1;a=xt(a);}return r;}
static U apply(const U *m,U x){U z=0;while(x){unsigned k=__builtin_ctzll(x);z^=m[k];x&=x-1;}return z;}
static U solve(const U *b,const U *c,U x){U z=0;while(x){unsigned i=63-__builtin_clzll(x);assert(b[i]);x^=b[i];z^=c[i];}return z;}
static void table(U t[16][16],const U *m){for(unsigned i=0;i<16;i++)for(unsigned j=0;j<16;j++)t[i][j]=apply(m,(U)j<<(4*i));}
static U map(const U t[16][16],U x){U z=0;for(unsigned i=0;x;i++,x>>=4)z^=t[i][x&15];return z;}
static void powers(U t[16][16],U a){for(unsigned i=0;i<16;i++){t[i][0]=1;for(unsigned j=1;j<16;j++)t[i][j]=mul(t[i][j-1],a);a=mul(t[i][15],a);}}
static U ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
U poly_init(void){__builtin_cpu_init();hw_enabled=!!__builtin_cpu_supports("pclmul");U start=ns(),b[64]={0},c[64]={0},m[64],inv[64],x=1;for(unsigned i=0;i<64;i++){m[i]=x;U v=x,z=1ull<<i;while(v){unsigned k=63-__builtin_clzll(v);if(!b[k]){b[k]=v;c[k]=z;break;}v^=b[k];z^=c[k];}assert(v);x=step(x);}p=solve(b,c,x);assert(p&1);for(unsigned i=0;i<64;i++)inv[i]=solve(b,c,1ull<<i);table(to,inv);table(from,m);
/* Polynomial long division of X^128 by X^64+p. Eliminate X^128 first. */
W r=(W)p<<64,mod=((W)1<<64)|p;mu=0;for(int i=63;i>=0;i--)if((r>>(i+64))&1){r^=mod<<i;mu|=1ull<<i;}
powers(forward,2);powers(reverse,(p>>1)|(1ull<<63));assert(mul(2,reverse[0][1])==1);return ns()-start;}
U poly_mod(void){return p;} U poly_mu(void){return mu;} U poly_bytes(void){return sizeof forward+sizeof reverse+sizeof to+sizeof from+sizeof p+sizeof mu;}
__attribute__((target("pclmul,sse2"))) static U mulhw(U a,U b){__m128i v=_mm_clmulepi64_si128(_mm_set_epi64x(0,a),_mm_set_epi64x(0,b),0);U lo=(U)_mm_cvtsi128_si64(v),hi=(U)_mm_cvtsi128_si64(_mm_srli_si128(v,8));U q1=(lo>>63)|(hi<<1);v=_mm_clmulepi64_si128(_mm_set_epi64x(0,q1),_mm_set_epi64x(0,mu),0);U q3=((U)_mm_cvtsi128_si64(_mm_srli_si128(v,8))^q1)>>1;v=_mm_clmulepi64_si128(_mm_set_epi64x(0,q3),_mm_set_epi64x(0,p),0);U bit=(hi^(U)_mm_cvtsi128_si64(_mm_srli_si128(v,8))^q3)&1;return lo^(U)_mm_cvtsi128_si64(v)^((U)-bit&p);}
int poly_supported(void){__builtin_cpu_init();return hw_enabled;}
U poly_mul(U a,U b){return mul(a,b);} U poly_mul_hw(U a,U b){return poly_supported()?mulhw(a,b):mul(a,b);}
static unsigned digits(U x){unsigned c=0;while(x){c+=(x&15)!=0;x>>=4;}return c;}
static U run(U n,U x,F f){if(!x||!n||n==UINT64_MAX)return x;if(n<=8){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;const U (*t)[16]=forward;if(digits(back)<digits(n)){t=reverse;n=back;}x=map(to,x);for(unsigned i=0;n;i++,n>>=4)if(n&15)x=f(x,t[i][n&15]);return map(from,x);}
U poly_scalar(U n,U x){return run(n,x,mul);} U poly_hw(U n,U x){return run(n,x,hw_enabled?mulhw:mul);} 
static F functions[]={poly_scalar,poly_hw};static volatile U sink;
U poly_measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *checksum){assert(mode<2&&count&&reps);assert(mode==0||poly_supported());F f=functions[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U elapsed=ns()-start;sink=z;*checksum=z;return elapsed;}
