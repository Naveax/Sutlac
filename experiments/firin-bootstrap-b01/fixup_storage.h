#ifndef FIRIN_FIXUP_STORAGE_H
#define FIRIN_FIXUP_STORAGE_H
#include "checked_buffer.h"
typedef struct {size_t at,target;int fast;} FirinCallFixup;
typedef struct {size_t at,target;} FirinBranchFixup;
/* Numeric code offsets survive reallocations of the code buffer.
 * Branch records may be truncated by speculative emitter rollback.
 * Call records survive all function bodies until final link/patch. */
static inline enum FirinBufferResult firin_branch_reserve(
    FirinBranchFixup **owner,size_t *capacity,size_t used,size_t limit){
    if(used>=limit||used>*capacity)return FIRIN_BUFFER_LIMIT;
    void *next;size_t cap;
    enum FirinBufferResult r=firin_buffer_reserve(*owner,*capacity,used+1,
        limit,sizeof(**owner),&next,&cap);
    if(r==FIRIN_BUFFER_OK){*owner=next;*capacity=cap;}
    return r;
}
static inline enum FirinBufferResult firin_call_reserve(
    FirinCallFixup **owner,size_t *capacity,size_t used,size_t limit){
    if(used>=limit||used>*capacity)return FIRIN_BUFFER_LIMIT;
    void *next;size_t cap;
    enum FirinBufferResult r=firin_buffer_reserve(*owner,*capacity,used+1,
        limit,sizeof(**owner),&next,&cap);
    if(r==FIRIN_BUFFER_OK){*owner=next;*capacity=cap;}
    return r;
}
/* Unemitted IR positions must never inherit an offset from another body.
 * The caller records all legal entries and the end sentinel explicitly. */
static inline size_t *firin_offsets_new(size_t count){
    if(!count||count>=SIZE_MAX/sizeof(size_t))return NULL;
    size_t *p=malloc((count+1)*sizeof(*p));
    if(p)for(size_t i=0;i<=count;i++)p[i]=SIZE_MAX;
    return p;
}
static inline int firin_offset_get(const size_t *p,size_t count,
                                  size_t target,size_t emitted,size_t *out){
    if(!p||target>count||p[target]==SIZE_MAX||p[target]>emitted)return 0;
    *out=p[target];return 1;
}
#endif
