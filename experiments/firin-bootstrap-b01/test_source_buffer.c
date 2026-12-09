#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/types.h>
static unsigned calls,fail_at,live;
static void *tracked_realloc(void *p,size_t n){
    if(++calls==fail_at)return NULL;
    int fresh=p==NULL;void *q=realloc(p,n);if(q&&fresh)live++;return q;
}
static void tracked_free(void *p){if(p){assert(live==1);live--;free(p);}}
#define FIRIN_SOURCE_REALLOC tracked_realloc
#define FIRIN_SOURCE_FREE tracked_free
#include "source_buffer.h"
static void test(size_t n,size_t limit,int nul,unsigned fail,enum FirinSourceResult want){
    FILE *f=tmpfile();assert(f);
    for(size_t i=0;i<n;i++)assert(fputc(nul&&i==n/2?0:(int)('a'+i%26),f)!=EOF);
    rewind(f);calls=0;fail_at=fail;
    unsigned char *p=NULL;size_t len=99;
    assert(firin_source_read(f,limit,&p,&len)==want);
    if(want==FIRIN_SOURCE_OK){assert(p&&len==n&&p[n]==0);for(size_t i=0;i<n;i++)assert(p[i]=='a'+i%26);tracked_free(p);}
    else assert(!p&&len==0);
    assert(!live);assert(fclose(f)==0);
}
static ssize_t broken(void *cookie,char *p,size_t n){(void)cookie;(void)p;(void)n;errno=EIO;return -1;}
int main(void){
    const size_t lens[]={0,1,4095,4096,4097,8192,65535,65536,65537,1048576};
    unsigned checks=0;
    for(size_t i=0;i<sizeof(lens)/sizeof(*lens);i++){size_t n=lens[i];test(n,n,0,0,FIRIN_SOURCE_OK);checks++;test(n,n+1,0,0,FIRIN_SOURCE_OK);checks++;if(n){test(n,n-1,0,0,FIRIN_SOURCE_LIMIT);checks++;test(n,n,1,0,FIRIN_SOURCE_NUL);checks++;}}
    for(unsigned k=1;k<=5;k++){test(65537,1048576,0,k,FIRIN_SOURCE_OOM);checks++;}
    test(0,SIZE_MAX,0,0,FIRIN_SOURCE_LIMIT);checks++;
    cookie_io_functions_t io={.read=broken};FILE *f=fopencookie(NULL,"r",io);assert(f);unsigned char *p=NULL;size_t n=99;calls=fail_at=0;assert(firin_source_read(f,4096,&p,&n)==FIRIN_SOURCE_IO&&!p&&!n&&!live);assert(fclose(f)==0);checks++;
    printf("B01_SOURCE_BUFFER %u PASS\n",checks);return 0;
}
