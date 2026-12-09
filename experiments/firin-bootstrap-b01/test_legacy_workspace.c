#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static size_t calls,fail_at,live;
static void *allocate(size_t n,size_t s){if(++calls==fail_at)return NULL;void *p=calloc(n,s);if(p)live++;return p;}
static void release(void *p){if(p){assert(live);live--;free(p);}}
#define FIRIN_GROUP_CALLOC allocate
#define FIRIN_GROUP_FREE release
#include "legacy_workspace.h"
int main(void){
    unsigned checks=0;FirinLegacyWorkspace w={0};
    for(size_t n=1;n<=8192;n++){
        calls=fail_at=0;assert(firin_legacy_begin(&w,n)&&w.count==n&&live==11);
#define CHECK(name,type) assert(w.name[0]==0&&w.name[n-1]==0);w.name[n-1]=(type)17;assert(w.name[n-1]==17);
        FIRIN_LEGACY_FIELDS(CHECK)
#undef CHECK
        assert(!firin_legacy_begin(&w,n)&&calls==11&&live==11);
        firin_legacy_end(&w);assert(!w.count&&!live);
#define EMPTY(name,type) assert(!w.name);
        FIRIN_LEGACY_FIELDS(EMPTY)
#undef EMPTY
        firin_legacy_end(&w);checks++;
    }
    for(size_t k=1;k<=11;k++){
        calls=0;fail_at=k;assert(!firin_legacy_begin(&w,8192)&&calls==k&&!live&&!w.count);
#define EMPTY(name,type) assert(!w.name);
        FIRIN_LEGACY_FIELDS(EMPTY)
#undef EMPTY
        checks++;
    }
    calls=fail_at=0;assert(!firin_legacy_begin(&w,0)&&!calls);checks++;
    assert(!firin_legacy_begin(&w,SIZE_MAX)&&!calls&&!live);checks++;
    printf("B01_LEGACY_WORKSPACE %u PASS\n",checks);return 0;
}
