#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "wide_liveness.h"
static uint32_t seed=UINT32_C(0x173ab229);
static uint32_t rnd(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
enum { N=48, V=31 };
/* Independent oracle: for each (node, local), walk reachable paths until
 * first use or kill. No fixed point equations or predecessor worklist. */
static unsigned reaches_use(const WideLiveNode *g,size_t n,size_t start,uint32_t bit){
    unsigned char seen[N]={0};size_t todo[N],used=0,read=0;
    if(start==WL_NONE)return 0;
    todo[used++]=start;seen[start]=1;
    while(read<used){
        WideLiveNode x=g[todo[read++]];
        if(x.use&bit)return 1;
        if(x.def&bit)continue;
        const size_t s[2]={x.next,x.branch};
        for(unsigned j=0;j<2;j++)if(s[j]!=WL_NONE){
            assert(s[j]<n);if(!seen[s[j]]){seen[s[j]]=1;todo[used++]=s[j];}
        }
    }
    return 0;
}
int main(void){
    WideLiveNode g[N];uint32_t in[N],out[N],conf[V];
    for(unsigned k=0;k<1500;k++){
        size_t n=1+rnd()%N;unsigned v=1+rnd()%V,a=rnd()%(v+1);
        for(size_t i=0;i<n;i++){
            unsigned which=rnd()%3;uint32_t bit=UINT32_C(1)<<(rnd()%v);
            g[i]=(WideLiveNode){which==1?bit:0,which==2?bit:0,
                rnd()%4?rnd()%n:WL_NONE,rnd()%3?WL_NONE:rnd()%n};
        }
        assert(wide_liveness(g,n,v,a,conf,in,out));
        for(size_t i=0;i<n;i++)for(unsigned j=0;j<v;j++){
            uint32_t bit=UINT32_C(1)<<j;
            assert(!!(in[i]&bit)==reaches_use(g,n,i,bit));
            assert(!!(out[i]&bit)==(reaches_use(g,n,g[i].next,bit)||reaches_use(g,n,g[i].branch,bit)));
        }
        for(unsigned j=0;j<v;j++)for(unsigned m=0;m<v;m++){
            uint32_t pair=(UINT32_C(1)<<j)|(UINT32_C(1)<<m);
            unsigned expected=0;
            uint32_t entry=((UINT32_C(1)<<a)-1)|in[0];
            if(j!=m){
                expected=(entry&pair)==pair;
                for(size_t i=0;i<n;i++)if((in[i]&pair)==pair||((out[i]|g[i].def)&pair)==pair)expected=1;
            }
            assert(!!(conf[j]&(UINT32_C(1)<<m))==expected);
        }
    }
    g[0]=(WideLiveNode){1,0,WL_NONE,WL_NONE};
    assert(!wide_liveness(g,0,1,0,conf,in,out));
    assert(!wide_liveness(g,1,32,0,conf,in,out));
    assert(!wide_liveness(g,1,1,2,conf,in,out));
    assert(!wide_liveness(g,1,0,0,conf,in,out));
    g[0].next=1;assert(!wide_liveness(g,1,1,0,conf,in,out));
    g[0]=(WideLiveNode){3,0,WL_NONE,WL_NONE};
    assert(!wide_liveness(g,1,2,0,conf,in,out));
    puts("WIDE_LIVENESS 1500 graph oracle cases 6 invalid PASS");return 0;
}
