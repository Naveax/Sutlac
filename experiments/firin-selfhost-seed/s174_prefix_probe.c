#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sched.h>
#include <assert.h>
typedef uint64_t U; typedef U(*F)(U,U,U);
#ifdef DIRECT
extern U base(U,U,U),direct(U,U,U);
static F fs[]={base,direct};
#else
extern U base(U,U,U),paira(U,U,U),pairb(U,U,U),pairtwo(U,U,U);
static F fs[]={base,paira,pairb,pairtwo};
#endif
enum { COUNT=sizeof(fs)/sizeof(*fs) };
static U state=0x6c1eb4c22bfba72aull;
static U rnd(void){state^=state<<13;state^=state>>7;return state^=state<<17;}
static U oracle(U n,U x,U a){U y=0;for(U i=0;i<n;i++,x+=a)y^=x;return y;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set)&&CPU_COUNT(&set)==1);unsigned count=0;
for(unsigned i=0;i<16000;i++){U n=i<8000?i%257:rnd()%40000,x=rnd(),a=rnd();switch(i%8){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;} U want=oracle(n,x,a);for(unsigned j=0;j<COUNT;j++){U got=fs[j](n,x,a);if(got!=want){printf("FAIL %u %llu %llx %llx\n",j,(unsigned long long)n,(unsigned long long)x,(unsigned long long)a);return 1;}count++;}}printf("ORACLE %u PASS\n",count);
U ns[]={0,1,2,3,4,7,8,11,12,127,256,1024,20000,32749};U as[]={0,1,-1ull,1ull<<37,-(1ull<<37),1ull<<63,22,0x9e3779b97f4a7c15ull};for(unsigned k=0;k<14;k++)for(unsigned h=0;h<8;h++){U n=ns[k],a=as[h];unsigned batch=n>1000?1000:10000;for(unsigned round=0;round<9;round++){int order[COUNT];for(int j=0;j<COUNT;j++)order[j]=j;for(int j=COUNT-1;j>0;j--){int p=rnd()%(j+1),v=order[j];order[j]=order[p];order[p]=v;}for(unsigned j=0;j<COUNT;j++){int p=order[j];U acc=0,t=now();for(unsigned i=0;i<batch;i++)acc^=fs[p](n,0x5abcdedafe123456ull+i,a);U dt=now()-t;sink=acc;if(round>=2)printf("RAW %llu %u %d %.3f\n",(unsigned long long)n,h,p,(double)dt/batch);}}}return 0;}
