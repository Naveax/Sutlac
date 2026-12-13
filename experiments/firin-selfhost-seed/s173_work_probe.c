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
static U state=0x764a3014b5acde71ull;
static U rnd(void){state^=state<<13;state^=state>>7;return state^=state<<17;}
static U oracle(U n,U x,U a){U y=0;for(U i=0;i<n;i++,x+=a)y^=x;return y;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
#define LIMIT 0x100000u
#define DENY 0x80000001u
#define ALLOW 0x80000002u
int main(void){cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set)&&CPU_COUNT(&set)==1);unsigned mask=s170_isa_detect();printf("MASK %u CPU %d\n",mask,sched_getcpu());
 U stride=0x9e3779b97f4a7c15ull; unsigned accepted=mask==3?ALLOW:DENY;
 for(unsigned i=0;i<6000;i++){U n=i<512?i:i<1024?32768-(i-512):rnd()%40000,x=rnd(),a=rnd();switch(i%8){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;}U want=oracle(n,x,a);assert(cold(n,x,a,0)==want);assert(cold(n,x,a,DENY)==want);assert(cold(n,x,a,LIMIT-1)==want);assert(cold(n,x,a,0xffffffffu)==want);U expect=want^oracle(n,x+1,a)^oracle(n,x+2,a);assert(batch_cached(n,x,a,3,0)==expect);assert(batch_cached(n,x,a,3,LIMIT-1)==expect);if(mask==3)assert(cold(n,x,a,ALLOW)==want);}
 printf("ORACLE %u PASS\n",6000*(mask==3?7:6));
 unsigned states=0;for(unsigned n=1024;n<=32768;n+=127){unsigned start=LIMIT-n;assert(cold_state(n,1,stride,start-1)==LIMIT-1);assert(cold_state(n,1,stride,start)==accepted);assert(cold_state(n,1,stride,start+1)==accepted);assert(cold_state(n,1,stride,DENY)==DENY);assert(cold_state(n,1,stride,0xffffffffu)==0xffffffffu);assert(cold_state(n,1,0,start)==start);assert(cold_state(n,1,stride,0)==n);states+=7;}
 printf("STATE %u PASS\n",states);
 U ns[]={127,1024,4096,20000,32749},counts[]={1,8,32,64,128,512,1000};for(unsigned k=0;k<5;k++)for(unsigned q=0;q<7;q++){U n=ns[k],calls=counts[q],reps=1000/calls+1;for(int round=0;round<9;round++){int order[]={0,1,2};for(int z=2;z>0;z--){int p=rnd()%(z+1),v=order[z];order[z]=order[p];order[p]=v;}for(int z=0;z<3;z++){int p=order[z];U t=now(),v=0;for(U j=0;j<reps;j++){if(p==0)v^=batch_base(n,j,stride,calls,0);else v^=batch_cached(n,j,stride,calls,p==1?0:DENY);}U dt=now()-t;sink=v;if(round>=2)printf("RAW %llu %llu %d %llu %llu\n",(unsigned long long)n,(unsigned long long)calls,p,(unsigned long long)dt,(unsigned long long)(reps*calls));}}}return 0;}
