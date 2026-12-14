#include <stdint.h>
typedef uint64_t U;typedef __uint128_t W;
/* Generic unsigned floor-sum parity, no signed overflow. */
static U fp(U n,U m,U a,U b){U p=0;while(n){if(a>=m){U q=a/m;a%=m;p^=(n>>1)&q;}if(b>=m){U q=b/m;b%=m;p^=n&q;}if(!a||n==1)break;if(a>m-a){a=m-a;b=m-1-b;p^=n>>1;}W y=(W)a*n+b;if(y<m)break;if(y>>64){n=(U)(y/m);b=(U)(y%m);}else{U z=(U)y;n=z/m;b=z%m;}U old=m;m=a;a=old;}return p&1;}
static U core(U n,U x,U a,unsigned mode){
 if(n<=1)return n?x:0;
 if(!a)return (n&1)?x:0;
 unsigned sh=__builtin_ctzll(a); U lowmask=(1ULL<<sh)-1, low=(n&1)?x&lowmask:0; unsigned bits=64-sh;
 x>>=sh;a>>=sh;U z=0;
 if(mode&4){U mask=UINT64_MAX>>sh;if(a>(mask>>1)){x=(x+(n-1)*a)&mask;a=(-a)&mask;}}
 z=((n&1)&x)^((n>>1)&1);
 for(unsigned k=1;k<bits;k++){
   U m=1ULL<<k, mask=m-1, count=n,start=x;
   if(mode&1){U period=m<<1;count=n&(period-1);if(!count)continue;if((mode&2)&&count>m){start=x+count*a;count=period-count;}}
   U p=((count>>1)&(a>>k))^(count&(start>>k));
   z|=((p^fp(count,m,a&mask,start&mask))&1)<<k;
 }
 return (z<<sh)|low;
}
U period_reduce(U n,U x,U a){return core(n,x,a,1);}
U period_complement(U n,U x,U a){return core(n,x,a,3);}
U period_reverse(U n,U x,U a){return core(n,x,a,7);}
U period_normal(U n,U x,U a){return core(n,x,a,0);}
