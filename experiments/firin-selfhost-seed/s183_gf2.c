#define _GNU_SOURCE
#include <stdint.h>
#include <time.h>
#include <assert.h>
#include <stddef.h>
typedef uint64_t U;typedef U(*F)(U,U);
static U basis[2][64][64],state[2][64][16][16],exp4[2][16][16][64],combo[2][16][16][16][16];
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U inverse(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
static U apply(const U*m,U x){U z=0;while(x){unsigned k=__builtin_ctzll(x);z^=m[k];x&=x-1;}return z;}
static U apply4(const U m[16][16],U x){U z=0;for(unsigned j=0;x;j++,x>>=4)z^=m[j][x&15];return z;}
static void make4(U m[16][16],const U *b){for(unsigned j=0;j<16;j++)for(unsigned v=0;v<16;v++){U z=0;for(unsigned k=0;k<4;k++)if(v>>k&1)z^=b[j*4+k];m[j][v]=z;}}
static U clock_ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
U initialize(void){U start=clock_ns();for(unsigned d=0;d<2;d++){
 for(unsigned k=0;k<64;k++)basis[d][0][k]=d?inverse(1ull<<k):step(1ull<<k);
 for(unsigned i=1;i<64;i++)for(unsigned k=0;k<64;k++)basis[d][i][k]=apply(basis[d][i-1],basis[d][i-1][k]);
 for(unsigned i=0;i<64;i++)make4(state[d][i],basis[d][i]);
 for(unsigned j=0;j<16;j++)for(unsigned v=0;v<16;v++){for(unsigned k=0;k<64;k++){U x=1ull<<k;for(unsigned b=0;b<4;b++)if(v>>b&1)x=apply(basis[d][4*j+b],x);exp4[d][j][v][k]=x;}make4(combo[d][j][v],exp4[d][j][v]);}
 }return clock_ns()-start;}
U table_bytes(unsigned mode){switch(mode){case 0:return sizeof basis;case 1:return sizeof state;case 2:return sizeof exp4;case 3:return sizeof combo;default:return 0;}}
static U run(U n,U x,unsigned mode){if(!x||!n||n==UINT64_MAX)return x;if(n<=256){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;if(back<=32){while(back--)x=inverse(x);return x;}unsigned d=__builtin_popcountll(back)<__builtin_popcountll(n);if(d)n=back;
 if(mode<2){while(n){unsigned k=__builtin_ctzll(n);x=mode?apply4(state[d][k],x):apply(basis[d][k],x);n&=n-1;}}
 else {for(unsigned j=0;n;j++,n>>=4){unsigned v=n&15;if(v)x=mode==2?apply(exp4[d][j][v],x):apply4(combo[d][j][v],x);}}return x;}
U basis_run(U n,U x){return run(n,x,0);}U state_run(U n,U x){return run(n,x,1);}U exponent_run(U n,U x){return run(n,x,2);}U combo_run(U n,U x){return run(n,x,3);}
static F functions[]={basis_run,state_run,exponent_run,combo_run};static volatile U sink;
U measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *checksum){assert(mode<4&&count&&reps);F f=functions[mode];U start=clock_ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U elapsed=clock_ns()-start;sink=z;*checksum=z;return elapsed;}
