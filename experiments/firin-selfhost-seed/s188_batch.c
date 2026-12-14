/* Reference-only GF(2) batch API. Each state is written; setup included. */
#include "s187_maps.c"
extern U combo_run(U n,U x);
static U factor(U n,int hw){U back=UINT64_MAX-n,z=1;const U (*tab)[256]=f8;if(occupied(back,8)<occupied(n,8)){n=back;tab=r8;}for(unsigned i=0;n;i++,n>>=8)if(n&255)z=hw?mulhw(z,tab[i][n&255]):mul(z,tab[i][n&255]);return z;}
static void baseline(U n,const U *in,U *out,size_t count){for(size_t i=0;i<count;i++)out[i]=combo_run(n,in[i]);}
static void factor_batch(U n,const U *in,U *out,size_t count){if(!count)return;if(!n||n==UINT64_MAX){for(size_t i=0;i<count;i++)out[i]=in[i];return;}U z=factor(n,hw_enabled);for(size_t i=0;i<count;i++){U x=map8(to8,in[i]);x=hw_enabled?mulhw(x,z):mul(x,z);out[i]=map8(from8,x);}}
static void direct_batch(U n,const U *in,U *out,size_t count){if(!count)return;if(!n||n==UINT64_MAX){for(size_t i=0;i<count;i++)out[i]=in[i];return;}U z=factor(n,hw_enabled),b[64],tab[8][256];for(unsigned i=0;i<64;i++){U x=map8(to8,1ull<<i);x=hw_enabled?mulhw(x,z):mul(x,z);b[i]=map8(from8,x);}for(unsigned j=0;j<8;j++){tab[j][0]=0;for(unsigned v=1;v<256;v++){unsigned bit=__builtin_ctz(v);tab[j][v]=tab[j][v&(v-1)]^b[8*j+bit];}}for(size_t i=0;i<count;i++)out[i]=map8(tab,in[i]);}
static void adaptive(U n,const U *in,U *out,size_t count){if(count>=512)direct_batch(n,in,out,count);else if(count>=4&&n>8&&UINT64_MAX-n>2)factor_batch(n,in,out,count);else baseline(n,in,out,count);}
typedef void(*BF)(U,const U*,U*,size_t);static BF bfs[]={baseline,factor_batch,direct_batch,adaptive};
void batch_run(unsigned mode,U n,const U *in,U *out,size_t count){assert(mode<4);bfs[mode](n,in,out,count);}
U batch_measure(unsigned mode,U n,const U *in,U *out,size_t count,unsigned reps){assert(mode<4&&count&&reps);U start=ns();for(unsigned j=0;j<reps;j++)bfs[mode](n,in,out,count);return ns()-start;}
