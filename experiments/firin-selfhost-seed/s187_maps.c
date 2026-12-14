/* Independent reference-only compact GF2 map geometry. Requires initialized S184 basis. */
#include "s184_poly.c"
static U to8[8][256],from8[8][256],f8[8][256],r8[8][256];
static U map4(const U t[16][16],U x){
#define D(i) t[i][(x>>(4*(i)))&15]
 U a=D(0)^D(1)^D(2)^D(3),b=D(4)^D(5)^D(6)^D(7),c=D(8)^D(9)^D(10)^D(11),d=D(12)^D(13)^D(14)^D(15);
#undef D
 return (a^b)^(c^d);}
static U map8(const U t[8][256],U x){
#define D(i) t[i][(x>>(8*(i)))&255]
 U a=D(0)^D(1),b=D(2)^D(3),c=D(4)^D(5),d=D(6)^D(7);
#undef D
 return (a^b)^(c^d);}
static unsigned occupied(U x,unsigned w){x|=x>>1;x|=x>>2;if(w==4){x&=0x1111111111111111ull;x=(x+(x>>4))&0x0303030303030303ull;}else{x|=x>>4;x&=0x0101010101010101ull;}return (unsigned)((x*0x0101010101010101ull)>>56);}
U maps_init(void){U start=ns();for(unsigned i=0;i<8;i++)for(unsigned j=0;j<256;j++){unsigned l=j&15,h=j>>4;to8[i][j]=to[2*i][l]^to[2*i+1][h];from8[i][j]=from[2*i][l]^from[2*i+1][h];f8[i][j]=mul(forward[2*i][l],forward[2*i+1][h]);r8[i][j]=mul(reverse[2*i][l],reverse[2*i+1][h]);}return ns()-start;}
U maps_bytes(void){return poly_bytes()+sizeof to8+sizeof from8+sizeof f8+sizeof r8;}
__attribute__((target("pclmul,sse2"))) static U run4(U n,U x){if(!x||!n||n==UINT64_MAX)return x;if(n<=8){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;const U (*t)[16]=forward;if(occupied(back,4)<occupied(n,4)){t=reverse;n=back;}x=map4(to,x);for(unsigned i=0;n;i++,n>>=4)if(n&15)x=mulhw(x,t[i][n&15]);return map4(from,x);}
__attribute__((target("pclmul,sse2"))) static U run8(U n,U x,int exp8){if(!x||!n||n==UINT64_MAX)return x;if(n<=8){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;unsigned width=exp8?8:4;unsigned d=occupied(back,width)<occupied(n,width);if(d)n=back;x=map8(to8,x);if(exp8){const U (*t)[256]=d?r8:f8;for(unsigned i=0;n;i++,n>>=8)if(n&255)x=mulhw(x,t[i][n&255]);}else{const U (*t)[16]=d?reverse:forward;for(unsigned i=0;n;i++,n>>=4)if(n&15)x=mulhw(x,t[i][n&15]);}return map8(from8,x);}
U map4_run(U n,U x){return hw_enabled?run4(n,x):poly_scalar(n,x);} U map8_run(U n,U x){return hw_enabled?run8(n,x,0):poly_scalar(n,x);} U map88_run(U n,U x){return hw_enabled?run8(n,x,1):poly_scalar(n,x);}
static U invstep(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
U map88_guarded(U n,U x){if(!x||!n||n==UINT64_MAX)return x;if(n<=12){while(n--)x=step(x);return x;}U back=UINT64_MAX-n;if(back<=2){while(back--)x=invstep(x);return x;}return map88_run(n,x);}
static F mf[]={poly_hw,map4_run,map8_run,map88_run,map88_guarded};
U maps_measure(unsigned mode,U n,const U *xs,size_t count,unsigned reps,U *checksum){assert(mode<5&&count&&reps);F f=mf[mode];U start=ns(),z=0;for(unsigned j=0;j<reps;j++)for(size_t i=0;i<count;i++)z+=f(n,xs[i]);U elapsed=ns()-start;sink=z;*checksum=z;return elapsed;}
