/* Test-only near-power progression with carry-bounded low drift. */
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <time.h>
typedef uint64_t U;typedef __uint128_t W;typedef U(*F)(U,U,U);
extern U base(U,U,U),split(U,U,U);
static U prefix(U t){return ((t&1)?t-1:0)^((t>>1)&1);}
static U segment(U n,U x,unsigned k,U b,int neg){U mask=(1ull<<k)-1,lo=x&mask;if(neg)lo-=(n-1)*b;return (base(n,lo,b)&mask)^((prefix((x>>k)+n)^prefix(x>>k))<<k);}
int near_try(U n,U x,U a,U *out){
 if(n<2||!a)return 0;
 if(a>>63){x+=(n-1)*a;a=0-a;}
 unsigned k=63-__builtin_clzll(a);if(k<16)return 0;
 U h=1ull<<k,b=a-h;int neg=0;
 if(k<63&&b>h/2){h<<=1;k++;b=h-a;neg=1;}
 if(!b||b>65535|| (W)(n-1)*b>=h)return 0;
 U mask=h-1,start=x&mask,span=(n-1)*b;
 if((neg?start:mask-start)>=span){*out=segment(n,x,k,b,neg);return 1;}
 U first=(neg?start:mask-start)/b+1;
 *out=segment(first,x,k,b,neg)^segment(n-first,x+first*a,k,b,neg);return 2;
}
U near_run(U n,U x,U a){U z;if(near_try(n,x,a,&z))return z;return split(n,x,a);}
static F fs[]={base,split,near_run};static volatile U sink;
static U ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
U measure(unsigned mode,U n,const U *xs,U a,size_t count,unsigned reps,U *checksum){assert(mode<3&&count&&reps);F f=fs[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i],a);U elapsed=ns()-start;sink=z;*checksum=z;return elapsed;}
