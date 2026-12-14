/* Reference-only carry-bounded two-term progression, with exact S171 fallback. */
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <time.h>
typedef uint64_t U;
extern U base(U,U,U),split(U,U,U),leaf(U,U,U),filter(U,U,U),fast(U,U,U),unit(U,U,U);
static U prefix(U t){return ((t&1)?t-1:0)^((t>>1)&1);}
static U powxor(U n,U x,unsigned j){U q=x>>j;return ((prefix(q+n)^prefix(q))<<j)^((n&1)?x&((1ull<<j)-1):0);}
static U segment(U n,U x,unsigned k,unsigned j,int borrow){U mask=(1ull<<k)-1,lo=x&mask;if(borrow)lo-=(n-1)<<j;return (powxor(n,lo,j)&mask)^(powxor(n,x>>k,0)<<k);}
/* If admitted, low field has at most one carry/borrow; both fields have power-of-two stride. */
int split_try(U n,U x,U a,U *out){
 if(n<2||!a)return 0;
 if(a>>63){x+=(n-1)*a;a=0-a;}
 U low=a&(0-a),hi=a-low;int borrow=0;
 if(!hi)return 0;
 if(hi&(hi-1)){hi=a+low;borrow=1;if(!hi||(hi&(hi-1)))return 0;}
 unsigned j=__builtin_ctzll(low),k=__builtin_ctzll(hi);
 if(k<=j)return 0;
 U mask=(1ull<<k)-1;
 if(n-1>(mask>>j))return 0;
 U start=x&mask,first=borrow?(start>>j)+1:((mask-start)>>j)+1;
 if(first>=n){*out=segment(n,x,k,j,borrow);return 1;}
 *out=segment(first,x,k,j,borrow)^segment(n-first,x+first*a,k,j,borrow);return 2;
}
U split_run(U n,U x,U a){U z;if(split_try(n,x,a,&z))return z;return base(n,x,a);}
static U clock_ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
typedef U(*F)(U,U,U);static F fs[]={base,split,leaf,filter,fast,unit};static volatile U sink;
U split_measure(unsigned mode,U n,const U *xs,U a,size_t count,unsigned reps,U *checksum){assert(mode<6&&count&&reps);F f=fs[mode];U start=clock_ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i],a);U dt=clock_ns()-start;sink=z;*checksum=z;return dt;}
