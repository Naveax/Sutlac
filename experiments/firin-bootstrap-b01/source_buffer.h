#ifndef FIRIN_BOOTSTRAP_SOURCE_BUFFER_H
#define FIRIN_BOOTSTRAP_SOURCE_BUFFER_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* Growth is proportional to input, not a fixed compiler buffer. The caller
 * owns the returned NUL-terminated allocation only on success. A policy
 * ceiling bounds memory use for untrusted input; it is not an IR limit. */
enum FirinSourceResult { FIRIN_SOURCE_OK, FIRIN_SOURCE_LIMIT,
    FIRIN_SOURCE_IO, FIRIN_SOURCE_NUL, FIRIN_SOURCE_OOM };
#ifndef FIRIN_SOURCE_REALLOC
#define FIRIN_SOURCE_REALLOC realloc
#endif
#ifndef FIRIN_SOURCE_FREE
#define FIRIN_SOURCE_FREE free
#endif
static enum FirinSourceResult firin_source_read(FILE *in, size_t limit,
                                               unsigned char **out, size_t *len){
    unsigned char *buf=NULL;
    size_t used=0,cap=limit<4096?limit:4096;
    enum FirinSourceResult result=FIRIN_SOURCE_OK;
    *out=NULL;*len=0;
    if(limit==SIZE_MAX)return FIRIN_SOURCE_LIMIT;
    buf=FIRIN_SOURCE_REALLOC(NULL,cap+1);
    if(!buf)return FIRIN_SOURCE_OOM;
    for(;;){
        size_t room=cap-used;
        if(room){
            size_t got=fread(buf+used,1,room,in);
            used+=got;
            if(ferror(in)){result=FIRIN_SOURCE_IO;break;}
            if(got<room){
                if(!feof(in))result=FIRIN_SOURCE_IO;
                break;
            }
        }
        /* Probe once before growing: exact-size streams need no extra allocation. */
        int byte=fgetc(in);
        if(byte==EOF){if(ferror(in)||!feof(in))result=FIRIN_SOURCE_IO;break;}
        if(used==limit){result=FIRIN_SOURCE_LIMIT;break;}
        size_t next=cap>limit/2?limit:cap*2;
        if(next==0)next=1;
        unsigned char *grown=FIRIN_SOURCE_REALLOC(buf,next+1);
        if(!grown){result=FIRIN_SOURCE_OOM;break;}
        buf=grown;cap=next;buf[used++]=(unsigned char)byte;
    }
    if(result==FIRIN_SOURCE_OK && memchr(buf,0,used))result=FIRIN_SOURCE_NUL;
    if(result!=FIRIN_SOURCE_OK){FIRIN_SOURCE_FREE(buf);return result;}
    buf[used]=0;*out=buf;*len=used;return result;
}
#endif
