#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
static int inject_fail;
static unsigned allocations;
static void *injected(size_t n,size_t s){allocations++;return inject_fail?NULL:calloc(n,s);}
#define FIRIN_CFG_CALLOC injected
enum Op { ICON, JZ, JMP, RET, EXIT, END_BODY };
typedef struct {enum Op op;uint64_t arg;size_t span;} Ins;
#include "cfg_workspace.h"
/* Independent transitive-closure oracle; graph traversal order not used. */
static enum FirinCfgResult reference(const Ins *p,size_t n){
    unsigned char reach[16]={1};int changed=1;
    assert(n&&n<=16);
    while(changed){changed=0;
        for(size_t i=0;i<n;i++)if(reach[i]){
            Ins x=p[i];if(x.op==RET||x.op==EXIT||x.op==END_BODY)continue;
            if(x.op==JZ||x.op==JMP){if(x.arg<n&&!reach[x.arg]){reach[x.arg]=1;changed=1;}}
            if(x.op!=JMP&&i+1<n&&!reach[i+1]){reach[i+1]=1;changed=1;}
        }
    }
    int bad=0,end=0;
    for(size_t i=0;i<n;i++)if(reach[i]){
        Ins x=p[i];if(x.op==END_BODY){end=1;continue;}if(x.op==RET||x.op==EXIT)continue;
        if((x.op==JZ||x.op==JMP)&&x.arg>=n)bad=1;
        if(x.op!=JMP&&i+1==n)bad=1;
    }
    /* If both failures are reachable, first failure is traversal-dependent. */
    if(bad&&end)return FIRIN_CFG_EMPTY;
    return bad?FIRIN_CFG_EDGE:end?FIRIN_CFG_REACHABLE_END:FIRIN_CFG_OK;
}
static uint32_t rng=0x13579bdf;
static uint32_t next(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
int main(void){
    unsigned checks=0,ambiguous=0;size_t span=99;
    assert(!firin_workspace_new(0,1)&&!firin_workspace_new(1,0)&&!firin_workspace_new(SIZE_MAX,2)&&!allocations);checks++;
    assert(firin_cfg_walk(NULL,0,&span)==FIRIN_CFG_EMPTY&&span==99);checks++;
    Ins one={EXIT,0,42};inject_fail=1;assert(firin_cfg_walk(&one,1,&span)==FIRIN_CFG_OOM&&span==99);inject_fail=0;checks++;
    assert(firin_cfg_walk(&one,1,&span)==FIRIN_CFG_OK&&span==42);checks++;
    Ins chain[8192];for(size_t i=0;i<8192;i++)chain[i]=(Ins){ICON,0,i};chain[8191].op=EXIT;
    assert(firin_cfg_walk(chain,8192,&span)==FIRIN_CFG_OK&&span==8191);checks++;
    chain[8191]=(Ins){JMP,0,8191};assert(firin_cfg_walk(chain,8192,&span)==FIRIN_CFG_OK&&span==8191);checks++;
    chain[8191]=(Ins){JMP,UINT64_MAX,8191};assert(firin_cfg_walk(chain,8192,&span)==FIRIN_CFG_EDGE&&span==8191);checks++;
    chain[8191]=(Ins){END_BODY,0,8191};assert(firin_cfg_walk(chain,8192,&span)==FIRIN_CFG_REACHABLE_END&&span==8191);checks++;
    for(unsigned k=0;k<10000;k++){
        Ins p[16];size_t n=1+next()%16;
        for(size_t i=0;i<n;i++){enum Op op=(enum Op)(next()%6);uint64_t arg=next()%(n+2);p[i]=(Ins){op,arg,i};}
        enum FirinCfgResult want=reference(p,n),got=firin_cfg_walk(p,n,&span);
        if(want==FIRIN_CFG_EMPTY){assert(got==FIRIN_CFG_EDGE||got==FIRIN_CFG_REACHABLE_END);ambiguous++;}
        else assert(got==want);
        assert(span<n);checks++;
    }
    printf("B01_CFG_WORKSPACE %u PASS ambiguous=%u\n",checks,ambiguous);return 0;
}
