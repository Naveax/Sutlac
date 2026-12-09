#ifndef FIRIN_CFG_WORKSPACE_H
#define FIRIN_CFG_WORKSPACE_H
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#ifndef FIRIN_CFG_CALLOC
#define FIRIN_CFG_CALLOC calloc
#endif
/* Allocate a zeroed, count-sized workspace without overflowing size_t. */
static inline void *firin_workspace_new(size_t count,size_t element){
    if(!count||!element||count>SIZE_MAX/element)return NULL;
    return FIRIN_CFG_CALLOC(count,element);
}
enum FirinCfgResult { FIRIN_CFG_OK, FIRIN_CFG_EMPTY, FIRIN_CFG_OOM,
    FIRIN_CFG_EDGE, FIRIN_CFG_REACHABLE_END };
typedef struct {size_t queued;unsigned char seen;} FirinCfgCell;
/* Body is the existing typed IR. Visit each reachable instruction once;
 * carry source positions and never form an out-of-range queue index. */
static inline enum FirinCfgResult firin_cfg_walk(const Ins *body,size_t count,size_t *span){
    if(!body||!count)return FIRIN_CFG_EMPTY;
    FirinCfgCell *cells=firin_workspace_new(count,sizeof(*cells));
    if(!cells)return FIRIN_CFG_OOM;
    enum FirinCfgResult result=FIRIN_CFG_OK;
    size_t tail=1;cells[0].seen=1;cells[0].queued=0;
    for(size_t h=0;h<tail;h++){
        size_t i=cells[h].queued;Ins x=body[i];*span=x.span;
        if(x.op==END_BODY){result=FIRIN_CFG_REACHABLE_END;break;}
        if(x.op==RET||x.op==EXIT)continue;
        size_t successors[2],ns=0;
        if(x.op==JZ||x.op==JMP){
            if(x.arg>=count){result=FIRIN_CFG_EDGE;break;}
            successors[ns++]=(size_t)x.arg;
        }
        if(x.op!=JMP)successors[ns++]=i+1;
        for(size_t j=0;j<ns;j++){
            size_t k=successors[j];
            if(k>=count){result=FIRIN_CFG_EDGE;break;}
            if(!cells[k].seen){
                if(tail>=count){result=FIRIN_CFG_EDGE;break;}
                cells[k].seen=1;cells[tail++].queued=k;
            }
        }
        if(result!=FIRIN_CFG_OK)break;
    }
    free(cells);return result;
}
#endif
