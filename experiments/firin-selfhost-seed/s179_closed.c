#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <time.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <sched.h>
typedef uint64_t U; typedef U(*F)(U,U,U);typedef int(*A)(U,U,U);
#define DECL(n) extern U n(U,U,U);extern int abi_##n(U,U,U);
DECL(base) DECL(branch) DECL(cmov) DECL(parity)
static F fs[]={base,branch,cmov,parity};static A ab[]={abi_base,abi_branch,abi_cmov,abi_parity};
static U seed=0x1b593d7b7a166891ull;
static U rng(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
static U brute(U n,U x,U a){U z=0;for(U i=0;i<n;i++,x+=a)z^=x;return z;}
static U now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static U rawclock(void){struct timespec t;assert(!syscall(SYS_clock_gettime,CLOCK_MONOTONIC_RAW,&t));return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){cpu_set_t c;assert(!sched_getaffinity(0,sizeof c,&c)&&CPU_COUNT(&c)==1);for(unsigned i=0;i<16000;i++){U n=i<256?i:rng()%32770,x=rng(),a=1ull<<(i%64);if(i&64)a=-a;if(i%7==0)a=rng();if(i%11==0)a=0;U want=brute(n,x,a);for(unsigned p=0;p<4;p++){assert(fs[p](n,x,a)==want);assert(ab[p](n,x,a));}}puts("BRUTE 64000 ABI 64000 PASS");fflush(stdout);
U ns[]={0,1,2,127,256,1024,20000,32749,1048576,16777216};U as[]={0,1,-1ull,1ull<<32,-(1ull<<32),1ull<<63,22,0x9e3779b97f4a7c15ull};
for(unsigned k=0;k<sizeof ns/sizeof *ns;k++)for(unsigned h=0;h<sizeof as/sizeof *as;h++){U n=ns[k],a=as[h];unsigned batch=(h>=6&&n>=1024)?1000:20000;for(unsigned j=0;j<11;j++){int order[]={0,1,2,3};for(int q=3;q>0;q--){int p=rng()%(q+1),v=order[q];order[q]=order[p];order[p]=v;}for(int q=0;q<4;q++){int p=order[q];U t=now(),v=0;for(unsigned i=0;i<batch;i++)v^=fs[p](n,0x123456789abcdefull+i,a);U dt=now()-t;sink=v;if(j>=4)printf("RAW %llu %u %d %llu %u\n",(unsigned long long)n,h,p,(unsigned long long)dt,batch);}}}
for(unsigned i=0;i<10001;i++){U a=rawclock(),b=rawclock();U c=now(),d=now();if(i)printf("CLOCK %llu %llu\n",(unsigned long long)(b-a),(unsigned long long)(d-c));}return 0;}
