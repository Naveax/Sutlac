#ifndef FIRIN_INLINE_WORKSPACE_H
#define FIRIN_INLINE_WORKSPACE_H
#include "workspace_group.h"
/* Called only on verified bodies. The caller retains the sealed IR buffer;
 * this pass owns scratch storage and publishes only a completed rewrite. */
static size_t inline_body(Ins *body,size_t count,size_t *start){
    if(!count||count>IMAX||*start>count)fail("inline workspace limit");
    size_t capacity=count>IMAX-INLINE_BUDGET?IMAX:count+INLINE_BUDGET;
    FirinWorkspaceSlot slots[]={{capacity,sizeof(Ins),NULL},
        {count+1,sizeof(size_t),NULL},{count+1,sizeof(unsigned char),NULL}};
    if(!firin_group_allocate(slots,sizeof(slots)/sizeof(*slots)))fail("inline workspace allocation failed");
    Ins *expanded=slots[0].data;size_t *remap=slots[1].data;
    unsigned char *target=slots[2].data;
    for(size_t i=0;i<=count;i++)remap[i]=SIZE_MAX;
    size_t out=0,d=0,extra=0;target[*start]=1;
    for(size_t i=0;i<count;i++)if(body[i].op==JZ||body[i].op==JMP){
        if(body[i].arg>=count)fail("inline branch target");
        target[body[i].arg]=1;
    }
    for(size_t i=0;i<count;){
        remap[i]=out;size_t consumed=0;
        /* Only literal/local arguments can be substituted or discarded.
         * Their evaluation is total, has no effects, and cannot mutate a local. */
        for(size_t a=0;a<=AMAX&&i+a<count;a++){
            if(a&&(target[i+a]||(body[i+a-1].op!=ICON&&body[i+a-1].op!=BCON&&body[i+a-1].op!=LOAD)))break;
            Ins call=body[i+a];if(call.op!=CALL||funcs[call.arg].argc!=a)continue;
            Template *t=&templates[call.arg];if(!t->count)continue;
            size_t peak=0,depth=0;
            for(size_t k=0;k<t->count;k++){
                enum Op op=t->code[k].op;if(op==ICON||op==BCON||op==LOAD){depth++;if(depth>peak)peak=depth;}else if(op!=CAST)depth--;
            }
            if(d+peak>SMAX||out+t->count+count-i-a-1>IMAX)continue;
            size_t growth=t->count>a+1?t->count-a-1:0;
            if(extra+growth>INLINE_BUDGET)continue;
            extra+=growth;
            if(t->count>capacity-out)fail("inline output limit");
            for(size_t k=0;k<t->count;k++){
                Ins x=t->code[k];if(x.op==LOAD){if(x.arg>=a)fail("inline argument index");x=body[i+x.arg];}x.span=call.span;expanded[out++]=x;
            }
            consumed=a+1;d++;break;
        }
        if(consumed){i+=consumed;continue;}
        if(out>=capacity)fail("inline output limit");
        Ins x=body[i++];expanded[out++]=x;
        switch(x.op){
        case ICON:case BCON:case LOAD:case READ:d++;break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:d--;break;
        case CALL:d=d-funcs[x.arg].argc+1;break;
        case STORE:case WRITE:case EXIT:case RET:case JZ:d--;break;
        case ASTORE:d-=2;break;
        case JMP:case END_BODY:case CAST:case ALOAD:case SHL64:case SHR64:break;
        }
    }
    remap[count]=out;
    for(size_t i=0;i<out;i++)if(expanded[i].op==JZ||expanded[i].op==JMP){
        if(expanded[i].arg>=count||remap[expanded[i].arg]>=out)fail("inline branch remap");
        expanded[i].arg=remap[expanded[i].arg];
    }
    if(remap[*start]>out)fail("inline prefix remap");
    *start=remap[*start];memcpy(body,expanded,out*sizeof(Ins));
    firin_group_release(slots,sizeof(slots)/sizeof(*slots));return out;
}
#endif
