#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <time.h>
typedef uint64_t U;typedef U(*F)(U,U,U);
extern U tab44(U,U,U),skip44(U,U,U),compact34(U,U,U),skip34(U,U,U),swar44(U,U,U),guard44(U,U,U);
static U f[64][64],b[64][64];
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U inv(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
static U apply(const U *a,U x){U z=0;while(x){z^=a[__builtin_ctzll(x)];x&=x-1;}return z;}
void initialize(void){for(unsigned j=0;j<64;j++){f[0][j]=step(1ull<<j);b[0][j]=inv(1ull<<j);}for(unsigned k=1;k<64;k++)for(unsigned j=0;j<64;j++){f[k][j]=apply(f[k-1],f[k-1][j]);b[k][j]=apply(b[k-1],b[k-1][j]);}}
U ref(U n,U i,U x){if(n<=i||!x)return x;U d=n-i,back=~d;if(!back)return x;const U(*p)[64]=f;if(__builtin_popcountll(back)<__builtin_popcountll(d)){d=back;p=b;}while(d){x=apply(p[__builtin_ctzll(d)],x);d&=d-1;}return x;}
static F fs[]={ref,tab44,skip44,compact34,skip34,swar44,guard44};static volatile U sink;
static U ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
U measure(unsigned mode,U n,U i,const U *xs,size_t count,unsigned reps,U *checksum){assert(mode<7&&count&&reps);F f0=fs[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t k=0;k<count;k++)z+=f0(n,i,xs[k]);U elapsed=ns()-start;sink=z;*checksum=z;return elapsed;}
