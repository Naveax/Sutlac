#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int reject;
static unsigned calls;
static void *inject(void *p,size_t n){calls++;return reject?NULL:realloc(p,n);}
#define FIRIN_BUFFER_REALLOC inject
#include "checked_buffer.h"
int main(void){
    void *p=NULL,*q;size_t cap=0,c;unsigned checks=0;
    assert(firin_buffer_reserve(p,cap,0,8192,4,&q,&c)==FIRIN_BUFFER_OK&&!q&&!c&&!calls);checks++;
    for(size_t i=1;i<=8192;i++){
        unsigned before=calls;
        assert(firin_buffer_reserve(p,cap,i,8192,4,&q,&c)==FIRIN_BUFFER_OK);
        assert(c>=i&&c<=8192&&calls-before==(i>cap));p=q;cap=c;
        uint32_t *a=p;for(size_t j=0;j<i-1;j++)assert(a[j]==(uint32_t)(j*37));a[i-1]=(uint32_t)((i-1)*37);checks++;
    }
    assert(firin_buffer_reserve(p,cap,8193,8192,4,&q,&c)==FIRIN_BUFFER_LIMIT&&q==p&&c==cap);checks++;
    assert(firin_buffer_reserve(p,cap,1,SIZE_MAX,4,&q,&c)==FIRIN_BUFFER_LIMIT&&q==p&&c==cap);checks++;
    reject=1;assert(firin_buffer_reserve(p,cap,8193,16384,4,&q,&c)==FIRIN_BUFFER_OOM&&q==p&&c==cap);checks++;
    for(size_t j=0;j<cap;j++){assert(((uint32_t*)p)[j]==(uint32_t)(j*37));}checks++;
    assert(firin_buffer_reserve(NULL,0,1,8,1,&q,&c)==FIRIN_BUFFER_OOM&&!q&&!c);checks++;
    reject=0;free(p);
    assert(firin_buffer_reserve(NULL,1,1,8,1,&q,&c)==FIRIN_BUFFER_LIMIT&&!q&&c==1);checks++;
    assert(firin_buffer_reserve(NULL,0,1,8,0,&q,&c)==FIRIN_BUFFER_LIMIT&&!q&&!c);checks++;
    unsigned char bytes[16];memset(bytes,0xaa,sizeof(bytes));
    assert(firin_rel32(bytes,16,0,16)&&!memcmp(bytes,"\x0c\0\0\0",4));checks++;
    assert(firin_rel32(bytes,16,8,0)&&!memcmp(bytes+8,"\xf4\xff\xff\xff",4));checks++;
    assert(firin_rel32(bytes,16,12,16)&&!memcmp(bytes+12,"\0\0\0\0",4));checks++;
    unsigned char snapshot[16];memcpy(snapshot,bytes,16);
    assert(!firin_rel32(bytes,16,13,0)&&!memcmp(snapshot,bytes,16));checks++;
    assert(!firin_rel32(bytes,16,SIZE_MAX,0)&&!memcmp(snapshot,bytes,16));checks++;
    assert(!firin_rel32(bytes,16,0,17)&&!memcmp(snapshot,bytes,16));checks++;
    assert(!firin_rel32(NULL,16,0,0));checks++;
    printf("B01_CHECKED_BUFFER %u PASS\n",checks);return 0;
}
