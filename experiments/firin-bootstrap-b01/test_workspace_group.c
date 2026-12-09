#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static size_t calls,fail_at,live;
static void *allocate(size_t n,size_t s){if(++calls==fail_at)return NULL;void *p=calloc(n,s);if(p)live++;return p;}
static void release(void *p){if(p){assert(live);live--;free(p);}}
#define FIRIN_GROUP_CALLOC allocate
#define FIRIN_GROUP_FREE release
#include "workspace_group.h"
int main(void){
    unsigned checks=0;
    for(size_t n=1;n<=8192;n++){
        FirinWorkspaceSlot slots[]={{n+1,sizeof(uint64_t),NULL},{n+1,sizeof(unsigned),NULL},{n+1,sizeof(unsigned char),NULL}};
        fail_at=0;calls=0;assert(firin_group_allocate(slots,3)&&live==3&&calls==3);
        uint64_t *a=slots[0].data;unsigned *b=slots[1].data;unsigned char *c=slots[2].data;
        assert(a[0]==0&&a[n]==0&&b[0]==0&&b[n]==0&&c[0]==0&&c[n]==0);
        a[n]=UINT64_MAX;b[n]=123;c[n]=7;assert(a[n]==UINT64_MAX&&b[n]==123&&c[n]==7);
        firin_group_release(slots,3);assert(!live&&!slots[0].data&&!slots[1].data&&!slots[2].data);
        firin_group_release(slots,3);assert(!live);checks++;
    }
    for(size_t k=1;k<=3;k++){
        FirinWorkspaceSlot slots[]={{17,8,NULL},{18,4,NULL},{19,1,NULL}};
        fail_at=k;calls=0;assert(!firin_group_allocate(slots,3)&&calls==k&&!live);
        for(size_t j=0;j<3;j++)assert(!slots[j].data);
        checks++;
    }
    FirinWorkspaceSlot bad[]={{1,1,NULL},{SIZE_MAX,2,NULL}};
    fail_at=0;calls=0;assert(!firin_group_allocate(bad,2)&&!calls&&!live);checks++;
    bad[1].count=0;assert(!firin_group_allocate(bad,2)&&!calls);checks++;
    bad[1].count=1;bad[1].element=0;assert(!firin_group_allocate(bad,2)&&!calls);checks++;
    assert(!firin_group_allocate(NULL,1)&&!firin_group_allocate(bad,0));checks++;
    bad[1].element=1;assert(firin_group_allocate(bad,2));void *saved=bad[0].data;
    assert(!firin_group_allocate(bad,2)&&bad[0].data==saved&&live==2);firin_group_release(bad,2);assert(!live);checks++;
    printf("B01_WORKSPACE_GROUP %u PASS\n",checks);return 0;
}
