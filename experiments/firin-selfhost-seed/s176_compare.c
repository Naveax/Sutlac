#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <sched.h>
#include <assert.h>
#include <stdlib.h>
typedef uint64_t U;typedef U(*F)(U,U,U,unsigned);
extern U s175(U,U,U,unsigned),shift(U,U,U,unsigned),reduce(U,U,U,unsigned),both(U,U,U,unsigned);
extern unsigned s170_isa_detect(void);
static F fs[]={s175,shift,reduce,both};
static U state=0x5ee08ab218766ed5ull;
static U rnd(void){state^=state<<13;state^=state>>7;return state^=state<<17;}
static U oracle(U n,U x,U a){U y=0;for(U i=0;i<n;i++,x+=a)y^=x;return y;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){cpu_set_t cpus;assert(!sched_getaffinity(0,sizeof cpus,&cpus)&&CPU_COUNT(&cpus)==1);unsigned mask=s170_isa_detect();unsigned allow=0x80000002u,deny=0x80000001u,checks=0;
for(unsigned i=0;i<8192;i++){U n=i<1024?i:i<2048?1024+i%32:i<3072?32768-i%32:rnd()%40000,x=rnd(),a=rnd();switch(i%9){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;case 5:a=0x9e3779b97f4a7c15ull;break;}U want=oracle(n,x,a);for(unsigned p=0;p<4;p++){assert(fs[p](n,x,a,deny)==want);assert(fs[p](n,x,a,0xfffff)==want);checks+=2;if(mask==3){assert(fs[p](n,x,a,allow)==want);checks++;}}}
printf("ORACLE %u MASK %u PASS\n",checks,mask);if(mask!=3)return 0;
U ns[]={127,256,1023,1024,1025,1055,4096,8192,16384,20000,32749,32768,32769};U as[]={22,0x9e3779b97f4a7c15ull,0x123456789abcdefull,-0x123456789abcdefull};
for(unsigned k=0;k<sizeof(ns)/sizeof(*ns);k++){for(unsigned h=0;h<sizeof(as)/sizeof(*as);h++){U n=ns[k],a=as[h];unsigned batch=n<1024?20000:2000;for(unsigned round=0;round<11;round++){int order[]={0,1,2,3};for(int z=3;z>0;z--){int p=rnd()%(z+1),v=order[z];order[z]=order[p];order[p]=v;}for(int j=0;j<4;j++){int p=order[j];U t=now(),v=0;for(unsigned i=0;i<batch;i++)v^=fs[p](n,0x123456789abcdefull+i,a,allow);U dt=now()-t;sink=v;if(round>=4)printf("RAW %llu %u %d %llu %u\n",(unsigned long long)n,h,p,(unsigned long long)dt,batch);}}}}
return 0;}
