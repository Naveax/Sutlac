#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <sched.h>
#include <dlfcn.h>
#include <assert.h>
typedef uint64_t U;
typedef U (*F)(U,U,U,U,U,U,U,U);
static U stamp(int mode){struct timespec t;int rc=mode?clock_gettime(CLOCK_MONOTONIC_RAW,&t):(int)syscall(SYS_clock_gettime,CLOCK_MONOTONIC_RAW,&t);assert(!rc);return (U)t.tv_sec*1000000000+t.tv_nsec;}
static U noop(U n,U a,U b,U c,U d,U e,U f,U g){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;return n;}
static volatile U sink;
static U rng=0x629d3d1e4a9b812full;
static U next(void){rng^=rng<<13;rng^=rng>>7;return rng^=rng<<17;}
static U invoke(F f,const U*w){return f(w[0],w[1],w[2],w[3],w[4],w[5],w[6],w[7]);}
int main(int argc,char**argv){
    if(argc<4||argc>9)return 64;
    unsigned count=(unsigned)argc-2;F fs[8]={noop};void* handles[8]={0};
    for(unsigned i=1;i<count;i++){handles[i]=dlopen(argv[i+2],RTLD_NOW|RTLD_LOCAL);if(!handles[i]){fprintf(stderr,"%s\n",dlerror());return 65;}void *p=dlsym(handles[i],"bench_kernel");if(!p)return 66;memcpy(&fs[i],&p,sizeof p);}
    cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set)&&CPU_COUNT(&set)==1);
    FILE*f=fopen(argv[1],"rb");assert(f);U records;assert(fread(&records,8,1,f)==1&&records>0&&records<=64);
    for(U row=0;row<records;row++){
        U w[8],want;assert(fread(w,8,8,f)==8&&fread(&want,8,1,f)==1);
        for(unsigned i=1;i<count;i++){U got=invoke(fs[i],w);if(got!=want){fprintf(stderr,"oracle row=%llu impl=%u got=%016llx want=%016llx\n",(unsigned long long)row,i,(unsigned long long)got,(unsigned long long)want);return 67;}}
        if(w[0]==0||w[0]==1||w[0]==2)continue;
        /* Each pair uses identical inputs, one dispatch boundary per call, random order. No overhead subtraction. */
        unsigned batches[]={1,64,512};
        for(unsigned mode=0;mode<2;mode++)for(unsigned bi=0;bi<3;bi++){
            unsigned batch=batches[bi];
            for(unsigned j=0;j<20;j++){
                unsigned order[8];for(unsigned i=0;i<count;i++)order[i]=i;
                for(unsigned i=count-1;i>0;i--){unsigned k=next()%(i+1),v=order[i];order[i]=order[k];order[k]=v;}
                for(unsigned q=0;q<count;q++){unsigned i=order[q];F fn=fs[i];U z=0;U start=stamp(mode);for(unsigned k=0;k<batch;k++){z^=invoke(fn,w);}U end=stamp(mode);sink=z;assert(z==((batch&1)?(i?want:w[0]):0));if(j>=3)printf("RAW %llu %u %u %u %u %llu\n",(unsigned long long)row,mode,batch,j-3,i,(unsigned long long)(end-start));}
            }
        }
    }
    assert(fgetc(f)==EOF);fclose(f);for(unsigned i=1;i<count;i++)dlclose(handles[i]);printf("ACCEPT %llu %u\n",(unsigned long long)records,count-1);return 0;
}
