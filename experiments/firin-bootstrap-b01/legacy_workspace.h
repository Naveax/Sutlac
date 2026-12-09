#ifndef FIRIN_LEGACY_WORKSPACE_H
#define FIRIN_LEGACY_WORKSPACE_H
#include "workspace_group.h"
#define FIRIN_LEGACY_FIELDS(X) \
    X(mod_bound,uint64_t) X(proven_index,unsigned char) \
    X(live_in,unsigned) X(live_out,unsigned) X(dead_span,size_t) \
    X(const_span,size_t) X(const_value,uint64_t) X(hoist_at,unsigned char) \
    X(cse_first,size_t) X(cse_at,unsigned char) X(fusion_entry,unsigned char)
typedef struct {
    size_t count;
#define FIELD(name,type) type *name;
    FIRIN_LEGACY_FIELDS(FIELD)
#undef FIELD
} FirinLegacyWorkspace;
static inline int firin_legacy_begin(FirinLegacyWorkspace *w,size_t count){
    if(w->count||!count)return 0;
#define SLOT(name,type) {count,sizeof(type),NULL},
    FirinWorkspaceSlot slots[]={FIRIN_LEGACY_FIELDS(SLOT)};
#undef SLOT
    if(!firin_group_allocate(slots,sizeof(slots)/sizeof(*slots)))return 0;
    size_t i=0;
#define BIND(name,type) w->name=slots[i++].data;
    FIRIN_LEGACY_FIELDS(BIND)
#undef BIND
    w->count=count;return 1;
}
static inline void firin_legacy_end(FirinLegacyWorkspace *w){
#define DROP(name,type) FIRIN_GROUP_FREE(w->name);w->name=NULL;
    FIRIN_LEGACY_FIELDS(DROP)
#undef DROP
    w->count=0;
}
#endif
