#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <immintrin.h>
#include <time.h>
typedef uint64_t U;typedef __uint128_t W;typedef U(*F)(U,U);
static const U P=0x13ed4a358913201ull;static U mu,tab[2][22][8],tab4[2][16][16];static int hw;
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U inv(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
static U mul(U a,U b){U z=0;while(b){z^=a&((U)-(b&1));b>>=1;a=(a<<1)^(P&(U)-(a>>63));}return z;}
__attribute__((target("pclmul,sse2"))) static U mulhw(U a,U b){__m128i v=_mm_clmulepi64_si128(_mm_set_epi64x(0,a),_mm_set_epi64x(0,b),0);U lo=(U)_mm_cvtsi128_si64(v),hi=(U)_mm_cvtsi128_si64(_mm_srli_si128(v,8));U q1=(lo>>63)|(hi<<1);v=_mm_clmulepi64_si128(_mm_set_epi64x(0,q1),_mm_set_epi64x(0,mu),0);U q3=((U)_mm_cvtsi128_si64(_mm_srli_si128(v,8))^q1)>>1;v=_mm_clmulepi64_si128(_mm_set_epi64x(0,q3),_mm_set_epi64x(0,P),0);U bit=(hi^(U)_mm_cvtsi128_si64(_mm_srli_si128(v,8))^q3)&1;return lo^(U)_mm_cvtsi128_si64(v)^((U)-bit&P);}
int initialize(void){__builtin_cpu_init();hw=!!__builtin_cpu_supports("pclmul");W r=(W)P<<64,mod=((W)1<<64)|P;mu=0;for(int k=63;k>=0;k--)if((r>>(k+64))&1){r^=mod<<k;mu|=1ull<<k;}for(unsigned d=0;d<2;d++){U a=d?(P>>1)|(1ull<<63):2;for(unsigned k=0;k<22;k++){tab[d][k][0]=1;for(unsigned j=1;j<8;j++)tab[d][k][j]=mul(tab[d][k][j-1],a);a=mul(tab[d][k][7],a);}a=d?(P>>1)|(1ull<<63):2;for(unsigned k=0;k<16;k++){tab4[d][k][0]=1;for(unsigned j=1;j<16;j++)tab4[d][k][j]=mul(tab4[d][k][j-1],a);a=mul(tab4[d][k][15],a);}}return hw;}
U multiply(U a,U b){return hw?mulhw(a,b):mul(a,b);}
static U eval(U p,U x){U z=0;while(p){z^=x&(U)-(p&1);p>>=1;x=step(x);}return z;}
static U eval4(U p,U x){U z=0;while(p){for(unsigned j=0;j<4;j++){z^=x&(U)-(p&1);p>>=1;x=step(x);}}return z;}
static unsigned occ(U n,unsigned w){unsigned c=0;while(n){c+=(n&((1u<<w)-1))!=0;n>>=w;}return c;}
static U run(U n,U x,unsigned width,unsigned fused,unsigned unroll){if(!n||!x||n==UINT64_MAX)return x;if(n<=16){while(n--)x=step(x);return x;}U back=~n;if(back<=2){while(back--)x=inv(x);return x;}unsigned d=0;if(n>>32&&occ(back,width)<occ(n,width)){n=back;d=1;}U p=1;unsigned k=0;while(n){unsigned digit=n&((1u<<width)-1);if(digit){U q=width==3?tab[d][k][digit]:tab4[d][k][digit];if(fused){if(p==1)p=q;else p=fused==2?multiply(p,q):mul(p,q);}else x=eval(q,x);}n>>=width;k++;}return fused?(unroll?eval4(p,x):eval(p,x)):x;}
U sequential(U n,U x){return run(n,x,3,0,0);}U fused_scalar(U n,U x){return run(n,x,3,1,0);}U fused3(U n,U x){return run(n,x,3,2,0);}U fused4(U n,U x){return run(n,x,4,2,0);}U fused4u(U n,U x){return run(n,x,4,2,1);}
void disable_vector(void){hw=0;}
static F fs[]={sequential,fused_scalar,fused3,fused4,fused4u};static volatile U sink;
static U ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
U measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *sum){assert(mode<5&&count&&reps);F f=fs[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U dt=ns()-start;sink=z;*sum=z;return dt;}
