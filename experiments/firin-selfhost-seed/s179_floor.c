#include <stdint.h>
typedef uint64_t U;typedef __uint128_t W;
/* Return parity only, so no 128-bit accumulator is necessary. */
static U fp(U n,U m,U a,U b,int reflect){U p=0;while(n){if(a>=m){U q=a/m;a%=m;p^=(n>>1)&q;}if(b>=m){U q=b/m;b%=m;p^=n&q;}if(!a||n==1)break;
/* floor((a*i+b)/m)+floor(((m-a)*i+(m-1-b))/m)==i. */
if(reflect&&a>m-a){a=m-a;b=m-1-b;p^=n>>1;}
W y=(W)a*n+b;if(y<m)break;if(y>>64){n=(U)(y/m);b=(U)(y%m);}else{U z=(U)y;n=z/m;b=z%m;}U old=m;m=a;a=old;}return p&1;}
U floor_plain(U n,U x,U a){U z=0;for(unsigned k=0;k<64;k++)z|=fp(n,1ull<<k,a,x,0)<<k;return z;}
U floor_reflect(U n,U x,U a){U z=0;for(unsigned k=0;k<64;k++)z|=fp(n,1ull<<k,a,x,1)<<k;return z;}
/* Initial power-of-two modulus normalization avoids two divisions per bit. */
U floor_mask(U n,U x,U a){U z=0;for(unsigned k=0;k<64;k++){U m=1ull<<k,mask=m-1;U p=((n>>1)&(a>>k))^(n&(x>>k));z|=((p^fp(n,m,a&mask,x&mask,1))&1)<<k;}return z;}
