#ifndef FIRIN_IR_STORAGE_H
#define FIRIN_IR_STORAGE_H
#include "checked_buffer.h"
/* Ins is the compiler's typed instruction record. Ownership is per body;
 * parser references survive relocation only as instruction indices. */
static enum FirinBufferResult firin_ir_reserve(Ins **owner,size_t *capacity,
                                                size_t need,size_t limit){
    void *grown;size_t next;
    enum FirinBufferResult r=firin_buffer_reserve(*owner,*capacity,need,limit,
                                                    sizeof(Ins),&grown,&next);
    if(r!=FIRIN_BUFFER_OK)return r;
    Ins *data=grown;
    for(size_t i=*capacity;i<next;i++)data[i]=(Ins){0};
    *owner=data;*capacity=next;return r;
}
static enum FirinBufferResult firin_ir_append(Ins **owner,size_t *capacity,
                                    size_t *count,size_t limit,Ins value){
    if(*count>=limit||*count>*capacity)return FIRIN_BUFFER_LIMIT;
    enum FirinBufferResult r=firin_ir_reserve(owner,capacity,*count+1,limit);
    if(r!=FIRIN_BUFFER_OK)return r;
    (*owner)[*count]=value;(*count)++;return r;
}
#endif
