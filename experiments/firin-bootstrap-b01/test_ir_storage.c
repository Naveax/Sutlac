#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
static int reject;
static void *inject(void *p,size_t n){return reject?NULL:realloc(p,n);}
#define FIRIN_BUFFER_REALLOC inject
enum Op { ICON, LOAD, STORE, JMP, EXIT };
typedef struct { enum Op op; uint64_t arg; size_t span; } Ins;
#include "ir_storage.h"
int main(void){
    enum { LIMIT=8192 };
    Ins *a=NULL,*b=NULL;size_t ca=0,cb=0,na=0,nb=0;unsigned checks=0;
    for(size_t i=0;i<LIMIT;i++){
        assert(firin_ir_append(&a,&ca,&na,LIMIT,(Ins){JMP,i^123,i})==FIRIN_BUFFER_OK);
        assert(na==i+1&&ca>=na&&ca<=LIMIT);
        for(size_t j=0;j<na;j++)assert(a[j].op==JMP&&a[j].arg==(j^123)&&a[j].span==j);
        if(i<257){assert(firin_ir_append(&b,&cb,&nb,LIMIT,(Ins){LOAD,i,2*i})==FIRIN_BUFFER_OK);assert(b[0].op==LOAD&&b[0].arg==0);}
        checks++;
    }
    Ins *saved=a;assert(firin_ir_append(&a,&ca,&na,LIMIT,(Ins){EXIT,0,0})==FIRIN_BUFFER_LIMIT&&a==saved&&na==LIMIT&&ca==LIMIT);checks++;
    saved=b;size_t old=cb;reject=1;
    assert(firin_ir_reserve(&b,&cb,LIMIT,LIMIT)==FIRIN_BUFFER_OOM&&b==saved&&cb==old&&nb==257);checks++;
    for(size_t i=0;i<nb;i++)assert(b[i].op==LOAD&&b[i].arg==i&&b[i].span==2*i);
    reject=0;assert(firin_ir_reserve(&b,&cb,LIMIT,LIMIT)==FIRIN_BUFFER_OK&&cb==LIMIT&&nb==257);checks++;
    for(size_t i=0;i<nb;i++)assert(b[i].op==LOAD&&b[i].arg==i&&b[i].span==2*i);
    for(size_t i=nb;i<cb;i++)assert(b[i].op==ICON&&b[i].arg==0&&b[i].span==0);
    checks++;
    free(a);free(b);a=NULL;ca=na=0;reject=1;
    assert(firin_ir_append(&a,&ca,&na,LIMIT,(Ins){ICON,1,0})==FIRIN_BUFFER_OOM&&!a&&!ca&&!na);checks++;
    reject=0;na=1;assert(firin_ir_append(&a,&ca,&na,LIMIT,(Ins){ICON,1,0})==FIRIN_BUFFER_LIMIT&&!a&&!ca&&na==1);checks++;
    unsigned char patch[4];assert(firin_rel32(patch,4,0,4));checks++;
    printf("B01_IR_STORAGE %u PASS\n",checks);return 0;
}
