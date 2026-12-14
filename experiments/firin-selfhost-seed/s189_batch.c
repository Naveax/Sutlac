/* Reference-only: setup-inclusive batch geometry. Exact in-place or disjoint. */
#include "s188_batch.c"
static void columns(U n,U b[64]) {
 U z=factor(n,hw_enabled);
 for(unsigned i=0;i<64;i++){
  U x=to8[i/8][1u<<(i%8)];
  x=hw_enabled?mulhw(x,z):mul(x,z);
  b[i]=map8(from8,x);
 }
}
static void nibble(U n,const U *in,U *out,size_t count){
 if(!count)return;
 if(!n||n==UINT64_MAX){for(size_t i=0;i<count;i++)out[i]=in[i];return;}
 U b[64],tab[16][16];columns(n,b);
 for(unsigned j=0;j<16;j++){tab[j][0]=0;for(unsigned k=0;k<4;k++)for(unsigned v=0;v<(1u<<k);v++)tab[j][v+(1u<<k)]=tab[j][v]^b[4*j+k];}
 for(size_t i=0;i<count;i++)out[i]=map4(tab,in[i]);
}
static void doubling(U n,const U *in,U *out,size_t count){
 if(!count)return;
 if(!n||n==UINT64_MAX){for(size_t i=0;i<count;i++)out[i]=in[i];return;}
 U b[64],tab[8][256];columns(n,b);
 for(unsigned j=0;j<8;j++){tab[j][0]=0;for(unsigned k=0;k<8;k++)for(unsigned v=0;v<(1u<<k);v++)tab[j][v+(1u<<k)]=tab[j][v]^b[8*j+k];}
 for(size_t i=0;i<count;i++)out[i]=map8(tab,in[i]);
}
static void policy(U n,const U *in,U *out,size_t count){
 if(!count)return;
 if(!n||n==UINT64_MAX){for(size_t i=0;i<count;i++)out[i]=in[i];return;}
 if(n<=8||UINT64_MAX-n<=2){baseline(n,in,out,count);return;}
 if(count>=256)doubling(n,in,out,count);
 else if(count>=64)nibble(n,in,out,count);
 else if(count>=4)factor_batch(n,in,out,count);
 else for(size_t i=0;i<count;i++)out[i]=map88_guarded(n,in[i]);
}
static BF modes[]={baseline,factor_batch,direct_batch,adaptive,nibble,doubling,policy};
void batch189_run(unsigned mode,U n,const U *in,U *out,size_t count){assert(mode<7);modes[mode](n,in,out,count);}
U batch189_measure(unsigned mode,U n,const U *in,U *out,size_t count,unsigned reps){assert(mode<7&&count&&reps);U start=ns();for(unsigned j=0;j<reps;j++)modes[mode](n,in,out,count);return ns()-start;}
