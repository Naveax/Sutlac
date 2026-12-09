/* R06 standalone signed exponent selector; no FIRIN emitter or timing claim. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
__extension__ typedef unsigned __int128 Wide;
typedef struct { Wide pos,neg; } Digits;
static unsigned weight(Wide x){return (unsigned)(__builtin_popcountll((uint64_t)x)+__builtin_popcountll((uint64_t)(x>>64)));}
static unsigned cost(Digits a){return weight(a.pos)+weight(a.neg);}
static Digits naf(uint64_t n){Wide t=(Wide)n*3,d=t^n;return (Digits){(t&d)>>1,((Wide)n&d)>>1};}
static Digits greedy(uint64_t n){Wide x=n,k=1;Digits r={0,0};while(x){if(x&1){if((x&3)==1){r.pos|=k;x--;}else{r.neg|=k;x++;}}x>>=1;k<<=1;}return r;}
static Digits select_digits(uint64_t n){
    uint64_t b=~n;Digits a=naf(n),z=naf(b),v[4]={{n,0},{0,b},a,{z.neg,z.pos}},best=v[0];
    for(unsigned j=1;j<4;j++)if(cost(v[j])<cost(best))best=v[j];
    return best;
}
static uint64_t step(uint64_t x){x^=x<<13;x^=x>>7;return x^(x<<17);}
static uint64_t inverse(uint64_t x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;return x^(x<<52);}
static uint64_t apply(const uint64_t c[64],uint64_t x){uint64_t r=0;while(x){r^=c[__builtin_ctzll(x)];x&=x-1;}return r;}
static uint64_t f[65][64],b[65][64];
static uint64_t jump(uint64_t p[65][64],uint64_t x,Wide n){for(unsigned j=0;n;j++,n>>=1)if(n&1)x=apply(p[j],x);return x;}
static uint64_t residue(Wide x){return (uint64_t)(x%UINT64_MAX);}
static Digits check(uint64_t n){
    Digits a=naf(n),g=greedy(n),v=select_digits(n);Wide bits=a.pos|a.neg;
    assert(a.pos==g.pos&&a.neg==g.neg&&a.pos-a.neg==(Wide)n);
    assert(!(a.pos&a.neg)&&!(bits&(bits>>1)));
    assert(residue(v.pos+UINT64_MAX-v.neg)==residue(n));
    assert(cost(v)<=weight(n)&&cost(v)<=weight(~n));return v;
}
static void check_jump(uint64_t n,uint64_t x){Digits v=check(n);assert(jump(b,jump(f,x,v.pos),v.neg)==jump(f,x,n));}
int main(void){
    for(unsigned i=0;i<64;i++){f[0][i]=step(UINT64_C(1)<<i);b[0][i]=inverse(UINT64_C(1)<<i);}
    for(unsigned k=1;k<=64;k++)for(unsigned i=0;i<64;i++){f[k][i]=apply(f[k-1],f[k-1][i]);b[k][i]=apply(b[k-1],b[k-1][i]);}
    for(unsigned i=0;i<64;i++){uint64_t x=UINT64_C(1)<<i;assert(f[64][i]==f[0][i]&&b[64][i]==b[0][i]&&jump(f,x,UINT64_MAX)==x&&apply(f[0],b[0][i])==x);}
    unsigned recodings=0,jumps=0;uint64_t seed=UINT64_C(0x3e19a7254f812db9),old=0,now=0;
    for(uint64_t n=0;n<65536;n++){check(n);recodings++;}
    const uint64_t edges[]={0,1,2,3,UINT64_MAX,UINT64_MAX-1,UINT64_MAX-33,32749,UINT64_C(0x5555555555555555),UINT64_C(0xaaaaaaaaaaaaaaaa),UINT64_C(0xf0f0f0f0f0f0f0f0)};
    for(unsigned i=0;i<sizeof(edges)/sizeof(*edges);i++){check_jump(edges[i],seed=step(seed));jumps++;}
    for(unsigned k=0;k<64;k++){uint64_t n=UINT64_C(1)<<k;for(int d=-33;d<=33;d++){if(d<0&&n<(uint64_t)(-d))continue;if(d>0&&n>UINT64_MAX-(uint64_t)d)continue;check_jump(n+(uint64_t)d,seed=step(seed));jumps++;}}
    for(unsigned i=0;i<100000;i++){uint64_t n=seed=step(seed);Digits v=check(n);unsigned a=weight(n),z=weight(~n);old+=a<z?a:z;now+=cost(v);recodings++;if(i<2048){check_jump(n,seed=step(seed));jumps++;}}
    printf("R06_SIGNED_NATIVE recodings=%u jumps=%u period=64 factors=%" PRIu64 "->%" PRIu64 " PASS\n",recodings,jumps,old,now);
    return 0;
}
