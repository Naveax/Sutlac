/* R07 bounded recurrence: constant-space Brent cycle skipping.
 * Standalone diagnostic, not a FIRIN emitter or frozen benchmark. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
__extension__ typedef unsigned __int128 Wide;
typedef struct { uint64_t i,t; unsigned status; } Result;
static uint64_t step(uint64_t t,uint64_t a,uint64_t i,uint64_t m){return ((t^a)+i)%m;}
static uint64_t width(uint64_t m){uint64_t b=1;while(b<m)b<<=1;return b;}
static uint64_t clamp(Wide x,uint64_t n){return x<n?(uint64_t)x:n;}
static Result direct(uint64_t n,uint64_t a,uint64_t m,uint64_t i,uint64_t t){
    if(i>=n)return (Result){i,t,0};
    if(!m)return (Result){i,t,75};
    while(i<n){t=step(t,a,i,m);i++;}
    return (Result){i,t,0};
}
static void region(uint64_t end,uint64_t m,const uint16_t *r,uint64_t *ip,uint64_t *tp){
    uint64_t i=*ip,t=*tp;
    if(i>=end)return;
    uint64_t phase=i%m,anchor_t=t,anchor_p=phase,power=1,len=0;
    while(i<end){
        t=r[t]+phase;if(t>=m)t-=m;
        i++;if(++phase==m)phase=0;len++;
        if(t==anchor_t&&phase==anchor_p){
            i+=((end-i)/len)*len;
            /* At most len-1 iterations remain; no further detector needed. */
            while(i<end){t=r[t]+phase;if(t>=m)t-=m;i++;if(++phase==m)phase=0;}
            break;
        }
        if(len==power){anchor_t=t;anchor_p=phase;power*=2;len=0;}
    }
    *ip=i;*tp=t;
}
static Result candidate(uint64_t n,uint64_t a,uint64_t m,uint64_t i,uint64_t t){
    if(i>=n)return (Result){i,t,0};
    if(!m)return (Result){i,t,75};
    if(m>257)return (Result){i,t,1};
    t=step(t,a,i,m);i++;
    if(i>=n)return (Result){i,t,0};
    if(m==1)return (Result){n,0,0};
    uint64_t b=width(m),hi=a&~(b-1),corr=(uint64_t)(((Wide)1<<64)%m);
    Wide all=((Wide)1<<64)-hi,safe=all-b+1;
    uint16_t r[257];
    for(uint64_t j=0;j<m;j++)r[j]=(uint16_t)((j^a)%m);
    region(clamp(safe,n),m,r,&i,&t);
    while(i<n&&(Wide)i<all){t=step(t,a,i,m);i++;}
    if(i<n){for(uint64_t j=0;j<m;j++)r[j]=(uint16_t)((r[j]+m-corr)%m);region(n,m,r,&i,&t);}
    return (Result){i,t,0};
}
/* Independent map-power oracle uses original u64 operations at absolute indices. */
static void oracle_region(uint64_t end,uint64_t a,uint64_t m,uint64_t *ip,uint64_t *tp){
    uint64_t i=*ip,t=*tp;if(i>=end)return;
    uint64_t len=end-i,count=len/m;
    if(count){
        uint16_t map[257],next[257];
        for(uint64_t j=0;j<m;j++){uint64_t x=j;for(uint64_t k=0;k<m;k++)x=step(x,a,i+k,m);map[j]=(uint16_t)x;}
        uint64_t q=count;while(q){if(q&1)t=map[t];q>>=1;if(q){for(uint64_t j=0;j<m;j++)next[j]=map[map[j]];for(uint64_t j=0;j<m;j++)map[j]=next[j];}}
        i+=count*m;
    }
    while(i<end){t=step(t,a,i,m);i++;}*ip=i;*tp=t;
}
static Result oracle(uint64_t n,uint64_t a,uint64_t m,uint64_t i,uint64_t t){
    if(i>=n||!m)return direct(n,a,m,i,t);
    if(m>257)return (Result){i,t,1};
    t=step(t,a,i,m);i++;
    uint64_t b=width(m);Wide all=((Wide)1<<64)-(a&~(b-1)),safe=all-b+1;
    oracle_region(clamp(safe,n),a,m,&i,&t);
    while(i<n&&(Wide)i<all){t=step(t,a,i,m);i++;}
    oracle_region(n,a,m,&i,&t);return (Result){i,t,0};
}
static uint64_t seed=UINT64_C(0x8c91db728ea12465);
static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
static void equal(Result a,Result b){assert(a.i==b.i&&a.t==b.t&&a.status==b.status);}
int main(void){
    unsigned small=0,huge=0,split=0,edges=0;
    for(uint64_t m=0;m<=257;m++)for(unsigned j=0;j<256;j++){
        uint64_t a=rnd(),i=rnd(),t=rnd();uint64_t n=clamp((Wide)i+j,UINT64_MAX);
        equal(candidate(n,a,m,i,t),direct(n,a,m,i,t));small++;
    }
    for(uint64_t m=1;m<=257;m++){
        uint64_t a=rnd(),t=rnd(),i=rnd()&65535,n=UINT64_MAX-(rnd()&65535);
        Result got=candidate(n,a,m,i,t);equal(got,oracle(n,a,m,i,t));huge++;
        uint64_t mid=i+(n-i)/2;Result first=candidate(mid,a,m,i,t);equal(candidate(n,a,m,mid,first.t),got);split++;
        Wide cut=((Wide)1<<64)-(a&~(width(m)-1));
        for(unsigned j=0;j<7;j++){
            Wide start=cut+j>=3?cut+j-3:0;
            i=clamp(start,UINT64_MAX);n=clamp((Wide)i+1024,UINT64_MAX);
            equal(candidate(n,a,m,i,t),direct(n,a,m,i,t));edges++;
        }
    }
    equal(candidate(0,0,0,0,7),(Result){0,7,0});edges++;
    equal(candidate(1,0,0,0,7),(Result){0,7,75});edges++;
    equal(candidate(1,0,65537,0,7),(Result){0,7,1});edges++;
    printf("R07_MODULO_NATIVE direct=%u huge=%u split=%u edges=%u PASS\n",small,huge,split,edges);
    return 0;
}
