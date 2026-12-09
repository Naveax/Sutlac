#ifndef FIRIN_CHECKED_BUFFER_H
#define FIRIN_CHECKED_BUFFER_H
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

enum FirinBufferResult { FIRIN_BUFFER_OK, FIRIN_BUFFER_LIMIT, FIRIN_BUFFER_OOM };
#ifndef FIRIN_BUFFER_REALLOC
#define FIRIN_BUFFER_REALLOC realloc
#endif
/* Failed growth preserves the original allocation and capacity. Capacity
 * is in elements; the policy limit and SIZE_MAX multiplication are checked
 * before allocating. No zero-size realloc. */
static enum FirinBufferResult firin_buffer_reserve(void *old, size_t capacity,
        size_t need, size_t limit, size_t element, void **out, size_t *new_capacity){
    *out=old;*new_capacity=capacity;
    if(!element||capacity>limit||need>limit||limit>SIZE_MAX/element||
       (!old&&capacity)||(old&&!capacity))return FIRIN_BUFFER_LIMIT;
    if(need<=capacity)return FIRIN_BUFFER_OK;
    size_t next=capacity?capacity:(limit<256?limit:256);
    while(next<need)next=next>limit/2?limit:next*2;
    void *p=FIRIN_BUFFER_REALLOC(old,next*element);
    if(!p)return FIRIN_BUFFER_OOM;
    *out=p;*new_capacity=next;return FIRIN_BUFFER_OK;
}
/* x86 rel32 uses signed distance from the end of its four-byte field.
 * Bounds are checked against emitted bytes, never allocated capacity. */
static int firin_rel32(unsigned char *data,size_t used,size_t at,size_t dest){
    if(!data||at>used||used-at<4||dest>used)return 0;
    size_t end=at+4;uint32_t value;
    if(dest>=end){size_t d=dest-end;if(d>INT32_MAX)return 0;value=(uint32_t)d;}
    else{size_t d=end-dest;if(d>UINT64_C(2147483648))return 0;value=UINT32_C(0)-(uint32_t)d;}
    for(unsigned i=0;i<4;i++)data[at+i]=(unsigned char)(value>>(8*i));
    return 1;
}
#endif
