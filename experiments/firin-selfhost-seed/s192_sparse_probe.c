#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <time.h>
#include <sched.h>
typedef uint64_t U;typedef U(*F)(U,U,U);typedef int(*A)(U,U,U);
#define DECL(n) extern U n(U,U,U);extern int abi_##n(U,U,U);
DECL(base) DECL(u2) DECL(u4) DECL(l6) DECL(l7)
static F fs[]={base,u2,u4,l6,l7};static A ab[]={abi_base,abi_u2,abi_u4,abi_l6,abi_l7};
static U st=0x9c2ad47f108923ebull;
static U rnd(void){st^=st<<13;st^=st>>7;return st^=st<<17;}
static U oracle(U n,U x,U a){U z=0;for(U i=0;i<n;i++,x+=a)z^=x;return z;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){cpu_set_t s;assert(!sched_getaffinity(0,sizeof s,&s)&&CPU_COUNT(&s)==1);for(unsigned i=0;i<12000;i++){U n=i<512?i:i<1024?32768-i%512:i<2048?1024+i%128:rnd()%40000,x=rnd(),a=rnd();switch(i%8){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;}U want=oracle(n,x,a);for(unsigned p=0;p<5;p++){U got=fs[p](n,x,a);if(got!=want){printf("FAIL %u %llu %llx %llx %llx %llx\n",p,(unsigned long long)n,(unsigned long long)x,(unsigned long long)a,(unsigned long long)want,(unsigned long long)got);return 1;}assert(ab[p](n,x,a));}}puts("ORACLE 60000 ABI 60000 PASS");
U ns[]={127,255,256,257,1023,1024,4096,8192,20000,32749,32768,32769};U as[]={22,0x9e3779b97f4a7c15ull,0x123456789abcdefull,-0x123456789abcdefull,0x100000001ull,0x4000000000000001ull,0x100000003ull,-0x100000003ull,0x100000007ull};for(unsigned k=0;k<12;k++)for(unsigned h=0;h<sizeof as/sizeof *as;h++){U n=ns[k],a=as[h];unsigned batch=n>1000?1000:10000;for(unsigned j=0;j<9;j++){int order[]={0,1,2,3,4};for(int q=4;q>0;q--){int r=rnd()%(q+1),v=order[q];order[q]=order[r];order[r]=v;}for(int q=0;q<5;q++){int p=order[q];U t=now(),v=0;for(unsigned i=0;i<batch;i++)v^=fs[p](n,0x5abcdedafe123456ull+i,a);U dt=now()-t;sink=v;if(j>=2)printf("RAW %llu %u %d %llu %u\n",(unsigned long long)n,h,p,(unsigned long long)dt,batch);}}}return 0;}
