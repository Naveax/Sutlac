/* Independent reference-only threshold probe; exact S183 tables. */
#include "s183_gf2.c"
static U hybrid(U n,U x,unsigned cutoff,unsigned backcut){if(!x||!n||n==UINT64_MAX)return x;if(n<=cutoff){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;if(back<=backcut){while(back--)x=inverse(x);return x;}unsigned d=__builtin_popcountll(back)<__builtin_popcountll(n);if(d)n=back;for(unsigned j=0;n;j++,n>>=4){unsigned v=n&15;if(v)x=apply4(combo[d][j][v],x);}return x;}
U hybrid4(U n,U x){return hybrid(n,x,4,2);} U hybrid8(U n,U x){return hybrid(n,x,8,4);} U hybrid16(U n,U x){return hybrid(n,x,16,8);} U hybrid32(U n,U x){return hybrid(n,x,32,16);}
static F hf[]={combo_run,hybrid4,hybrid8,hybrid16,hybrid32};
U hybrid_measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *checksum){assert(mode<5&&count&&reps);F f=hf[mode];U start=clock_ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U elapsed=clock_ns()-start;sink=z;*checksum=z;return elapsed;}
