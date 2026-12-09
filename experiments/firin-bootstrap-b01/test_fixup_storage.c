#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int reject;
static void *inject(void *p,size_t n){return reject?NULL:realloc(p,n);}
#define FIRIN_BUFFER_REALLOC inject
#include "fixup_storage.h"
int main(void){
    enum { LIMIT=8192 };
    FirinBranchFixup *b=NULL;FirinCallFixup *c=NULL;
    size_t bc=0,cc=0,nb=0,nc=0,checks=0;
    for(size_t i=0;i<LIMIT;i++){
        assert(firin_branch_reserve(&b,&bc,nb,LIMIT)==FIRIN_BUFFER_OK);
        b[nb++]=(FirinBranchFixup){i*4,i};
        assert(firin_call_reserve(&c,&cc,nc,LIMIT)==FIRIN_BUFFER_OK);
        c[nc++]=(FirinCallFixup){i*5,i%16,(int)(i%2)};
        assert(b[0].at==0&&c[0].at==0&&b[i].target==i&&c[i].target==i%16);
        checks++;
    }
    for(size_t i=0;i<LIMIT;i++){
        assert(b[i].at==i*4&&b[i].target==i&&c[i].at==i*5&&c[i].target==i%16&&c[i].fast==(int)(i%2));
    }
    checks++;
    assert(firin_branch_reserve(&b,&bc,nb,LIMIT)==FIRIN_BUFFER_LIMIT);
    assert(firin_call_reserve(&c,&cc,nc,LIMIT)==FIRIN_BUFFER_LIMIT);checks++;
    nb=5;assert(firin_branch_reserve(&b,&bc,nb,LIMIT)==FIRIN_BUFFER_OK);
    b[nb++]=(FirinBranchFixup){99,100};
    assert(b[4].target==4&&b[5].target==100&&c[nc-1].target==(LIMIT-1)%16);checks++;
    free(b);free(c);b=NULL;c=NULL;bc=cc=nb=nc=0;
    reject=1;
    assert(firin_branch_reserve(&b,&bc,nb,LIMIT)==FIRIN_BUFFER_OOM&&!b&&!bc);
    assert(firin_call_reserve(&c,&cc,nc,LIMIT)==FIRIN_BUFFER_OOM&&!c&&!cc);checks++;
    reject=0;
    assert(firin_branch_reserve(&b,&bc,0,LIMIT)==FIRIN_BUFFER_OK);
    FirinBranchFixup *saved=b;size_t saved_cap=bc;b[0]=(FirinBranchFixup){7,9};
    reject=1;assert(firin_branch_reserve(&b,&bc,bc,LIMIT)==FIRIN_BUFFER_OOM&&b==saved&&bc==saved_cap&&b[0].target==9);checks++;
    reject=0;free(b);
    assert(!firin_offsets_new(0)&&!firin_offsets_new(SIZE_MAX));checks++;
    for(size_t n=1;n<=LIMIT;n++){
        size_t *p=firin_offsets_new(n);assert(p);
        size_t out=123;
        assert(!firin_offset_get(p,n,0,100,&out)&&out==123);
        p[0]=0;p[n]=100;
        assert(firin_offset_get(p,n,0,100,&out)&&out==0);
        assert(firin_offset_get(p,n,n,100,&out)&&out==100);
        assert(!firin_offset_get(p,n,n+1,100,&out)&&out==100);
        assert(!firin_offset_get(p,n,n,99,&out)&&out==100);
        free(p);checks++;
    }
    unsigned char code[4];assert(firin_rel32(code,4,0,4));checks++;
    printf("B01_FIXUP_STORAGE %zu PASS\n",checks);return 0;
}
