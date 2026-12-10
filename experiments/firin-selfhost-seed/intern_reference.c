/* Independent reference: valid ASCII long-identifier streams separated by spaces.
 * Same packed input and four-u64 output records, first-seen numbering.
 * Not a general SUTLAC lexer. Portable C17/C++20 on Linux x86-64.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned char data[65536+7];
static uint64_t keys[2048][2], out[4*(8192+1)];
static unsigned slots[4096];
int main(void) {
    uint64_t n;
    if(fread(&n,8,1,stdin)!=1) return 74;
    if(n>65536) return 65;
    size_t bytes=(size_t)((n+7)&~UINT64_C(7));
    if(fread(data,1,bytes,stdin)!=bytes) return 74;
    for(size_t i=(size_t)n;i<bytes;i++) if(data[i]) return 65;
    size_t p=0,count=0; unsigned nn=0;
    while(p<n) {
        if(data[p]==' '){++p;continue;}
        size_t s=p; uint64_t a=0,b=0;
        while(p<n && data[p]!=' '){
            unsigned x=data[p], j=(unsigned)(p-s);
            if(j>=16 || !((x>='A'&&x<='Z')||(x>='a'&&x<='z')||x=='_'||(j&&x>='0'&&x<='9'))) return 65;
            if(j<8)a=a*256+x;else b=b*256+x;
            ++p;
        }
        if(p-s<=8) return 65;
        unsigned j=(unsigned)((a*UINT64_C(11400714819323198485)+b*UINT64_C(14029467366897019727))>>52), id=slots[j];
        while(id && (keys[id-1][0]!=a || keys[id-1][1]!=b)){j=(j+1)&4095;id=slots[j];}
        if(!id){
            if(nn==2048){if(fwrite(out,8,count,stdout)!=count)return 74;return 65;}
            keys[nn][0]=a;keys[nn][1]=b;id=++nn;slots[j]=id;
        }
        if(count+4>sizeof(out)/sizeof(out[0])-4)return 65;
        out[count++]=1;out[count++]=s;out[count++]=p-s;out[count++]=(UINT64_C(1)<<63)+(id-1);
    }
    out[count++]=0;out[count++]=n;out[count++]=0;out[count++]=0;
    return fwrite(out,8,count,stdout)==count?0:74;
}
