#ifndef FIRIN_SSA_WORKSPACE_H
#define FIRIN_SSA_WORKSPACE_H
#include <stddef.h>
#include <stdint.h>
#include <limits.h>

typedef struct {size_t blocks,values,preds,uses;} FirinSsaSizes;
static inline int firin_size_add(size_t a,size_t b,size_t *out){
    if(b>SIZE_MAX-a)return 0;
    *out=a+b;return 1;
}
static inline int firin_size_mul(size_t a,size_t b,size_t *out){
    if(a&&b>SIZE_MAX/a)return 0;
    *out=a*b;return 1;
}
/* Index zero is reserved in value/use/predecessor tables. Preserve the
 * existing conservative bounds, but scale them by the verified body size. */
static inline int firin_ssa_sizes(size_t count,size_t locals,size_t args,FirinSsaSizes *out){
    FirinSsaSizes s={0};size_t a,b,c;
    *out=s;
    if(!count||args>locals||
       !firin_size_add(count,1,&s.blocks)||
       !firin_size_add(locals,3,&a)||!firin_size_mul(count,a,&b)||
       !firin_size_add(b,locals,&c)||!firin_size_add(c,4,&s.values)||
       !firin_size_mul(s.blocks,2,&a)||!firin_size_add(a,1,&s.preds)||
       !firin_size_add(args,2,&a)||!firin_size_mul(s.values,a,&b)||
       !firin_size_add(locals,1,&a)||!firin_size_mul(s.blocks,2,&c)||
       !firin_size_mul(c,a,&c)||!firin_size_add(b,c,&s.uses))return 0;
    /* SSA and liveness IDs and queue indices are unsigned. */
    if(s.blocks>UINT_MAX||s.values>UINT_MAX||s.preds>UINT_MAX||s.uses>UINT_MAX)return 0;
    *out=s;return 1;
}
#endif
