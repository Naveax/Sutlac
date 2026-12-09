#ifndef FIRIN_WORKSPACE_GROUP_H
#define FIRIN_WORKSPACE_GROUP_H
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#ifndef FIRIN_GROUP_CALLOC
#define FIRIN_GROUP_CALLOC calloc
#endif
#ifndef FIRIN_GROUP_FREE
#define FIRIN_GROUP_FREE free
#endif
typedef struct {size_t count,element;void *data;} FirinWorkspaceSlot;
/* Each descriptor owns one allocation. Caller publishes typed pointers only
 * after the complete group succeeds. Failure leaves every descriptor empty. */
static inline void firin_group_release(FirinWorkspaceSlot *slots,size_t length){
    for(size_t i=0;i<length;i++){FIRIN_GROUP_FREE(slots[i].data);slots[i].data=NULL;}
}
static inline int firin_group_allocate(FirinWorkspaceSlot *slots,size_t length){
    if(!slots||!length)return 0;
    for(size_t i=0;i<length;i++){
        if(slots[i].data||!slots[i].count||!slots[i].element||
           slots[i].count>SIZE_MAX/slots[i].element)return 0;
    }
    for(size_t i=0;i<length;i++){
        slots[i].data=FIRIN_GROUP_CALLOC(slots[i].count,slots[i].element);
        if(!slots[i].data){firin_group_release(slots,length);return 0;}
    }
    return 1;
}
#endif
