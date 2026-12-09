#ifndef FIRIN_WIDE_LIVENESS_H
#define FIRIN_WIDE_LIVENESS_H
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>

#define WL_NONE SIZE_MAX
/* A node has at most one use/def of a logical local. Branch successors are
 * verified indices, or WL_NONE. No machine register identities here. */
typedef struct { uint32_t use, def; size_t next, branch; } WideLiveNode;
typedef struct { size_t from, link; } WidePred;
/* Return 1 on success; 0 for invalid inputs/allocation failure.
 * Worklist has at most n entries. Every change is monotonic in 31 bits.
 * Out-of-range bits, malformed edges, and size overflow fail closed. */
static int wide_liveness(const WideLiveNode *nodes,size_t n,unsigned count,
                         unsigned argc,uint32_t *conflict,uint32_t *live_in,
                         uint32_t *live_out){
    if(!nodes||!n||count>31||argc>count||!conflict||!live_in||!live_out||
       n>SIZE_MAX/sizeof(size_t)||n>SIZE_MAX/sizeof(WidePred)/2)return 0;
    const uint32_t mask=(UINT32_C(1)<<count)-1;
    size_t *head=malloc(n*sizeof(*head)),*queue=malloc(n*sizeof(*queue));
    WidePred *pred=malloc(n*2*sizeof(*pred));
    unsigned char *queued=calloc(n,1);
    int ok=0;
    if(!head||!queue||!pred||!queued)goto finish;
    for(size_t i=0;i<n;i++){
        head[i]=WL_NONE;queue[i]=n-1-i;queued[i]=1;live_in[i]=live_out[i]=0;
        if((nodes[i].use|nodes[i].def)&~mask)goto finish;
        if((nodes[i].use&&(nodes[i].use&(nodes[i].use-1)))||
           (nodes[i].def&&(nodes[i].def&(nodes[i].def-1))))goto finish;
    }
    size_t edges=0;
    for(size_t i=0;i<n;i++){
        const size_t s[2]={nodes[i].next,nodes[i].branch};
        for(unsigned j=0;j<2;j++){
            if(s[j]==WL_NONE)continue;
            if(s[j]>=n)goto finish;
            pred[edges]=(WidePred){i,head[s[j]]};head[s[j]]=edges++;
        }
    }
    size_t read=0,write=0,pending=n;
    while(pending){
        size_t i=queue[read];read=(read+1)%n;pending--;queued[i]=0;
        WideLiveNode x=nodes[i];uint32_t out=0;
        if(x.next!=WL_NONE)out|=live_in[x.next];
        if(x.branch!=WL_NONE)out|=live_in[x.branch];
        uint32_t in=x.use|(out&~x.def);
        live_out[i]=out;
        if(in==live_in[i])continue;
        live_in[i]=in;
        for(size_t p=head[i];p!=WL_NONE;p=pred[p].link){
            size_t k=pred[p].from;
            if(!queued[k]){
                if(pending==n)goto finish;
                queue[write]=k;write=(write+1)%n;pending++;queued[k]=1;
            }
        }
    }
    for(unsigned v=0;v<count;v++)conflict[v]=0;
    for(size_t i=0;i<n;i++){
        /* A dead STORE still executes and must not clobber a live local.
         * Union cliques are conservative across branches. */
        uint32_t before=live_in[i],after=live_out[i]|nodes[i].def;
        for(unsigned v=0;v<count;v++){
            uint32_t bit=UINT32_C(1)<<v;
            if(before&bit)conflict[v]|=before&~bit;
            if(after&bit)conflict[v]|=after&~bit;
        }
    }
    /* Prologue initializes every parameter, including dead parameters.
     * Keep all parameters mutually disjoint and separate from entry live. */
    uint32_t entry=((UINT32_C(1)<<argc)-1)|live_in[0];
    for(unsigned v=0;v<count;v++){
        uint32_t bit=UINT32_C(1)<<v;
        if(entry&bit)conflict[v]|=entry&~bit;
    }
    ok=1;
finish:
    free(head);free(queue);free(pred);free(queued);return ok;
}
#endif
