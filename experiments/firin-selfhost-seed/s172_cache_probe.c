#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sched.h>
#include <assert.h>
typedef uint64_t U;
extern U cold(U,U,U,unsigned),cold_state(U,U,U,unsigned),batch_base(U,U,U,U,unsigned),batch_cached(U,U,U,U,unsigned);
extern unsigned s170_isa_detect(void);
static U state=0xb8e13a91f4fd0123ull;
static U rnd(void){state^=state<<13;state^=state>>7;return state^=state<<17;}
static U oracle(U n,U x,U a){U y=0;for(U i=0;i<n;i++,x+=a)y^=x;return y;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set)&&CPU_COUNT(&set)==1);unsigned mask=s170_isa_detect();printf("MASK %u CPU %d\n",mask,sched_getcpu());
 for(int i=0;i<4000;i++){U n=i<512?(U)i:i<1024?32768-(U)(i-512):rnd()%40000,x=rnd(),a=rnd();switch(i%8){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;} U want=oracle(n,x,a);assert(cold(n,x,a,0)==want);assert(cold(n,x,a,1)==want);U expected=0;for(U j=0;j<3;j++)expected^=oracle(n,x+j,a);assert(batch_cached(n,x,a,3,0)==expected);assert(batch_cached(n,x,a,3,1)==expected);assert(batch_base(n,x,a,3,0)==expected);}
 puts("ORACLE 20000 PASS");U a=0x9e3779b97f4a7c15ull;assert(cold_state(20000,1,a,0)==(mask==3?2:1));assert(cold_state(20000,1,a,1)==1);assert(cold_state(127,1,a,0)==0);assert(cold_state(20000,1,0,0)==0);assert(cold_state(32769,1,a,0)==0);puts("CACHE_STATES 5 PASS");
 U ns[]={127,256,1024,4096,20000,32749};for(int k=0;k<6;k++){U n=ns[k];for(int j=0;j<11;j++){int order[]={0,1,2,3};for(int z=3;z>0;z--){int p=rnd()%(z+1),v=order[z];order[z]=order[p];order[p]=v;}for(int z=0;z<4;z++){int p=order[z];U t=now(),v=0,loops=1000;if(p==0)v=batch_base(n,1,a,loops,0);else if(p==1)v=batch_cached(n,1,a,loops,0);else if(p==2)v=batch_cached(n,1,a,loops,1);else{loops=50;for(U i=0;i<loops;i++)v^=cold(n,1+i,a,0);}U dt=now()-t;sink=v;if(j>=3)printf("RAW %llu %d %llu %llu\n",(unsigned long long)n,p,(unsigned long long)dt,(unsigned long long)loops);}}}return 0;}
