/* Test-only independent scalar oracle, CPU/OS feature check, ABI and batch timer. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
typedef uint64_t U;
typedef U (*F)(U,U,U);
typedef int (*A)(U,U,U);
#define DECL(n) extern U n(U,U,U);
DECL(base) DECL(w4l4) DECL(w8l4) DECL(w8l6) DECL(w8l7)
extern int abi_w4l4(U,U,U),abi_w8l4(U,U,U),abi_w8l6(U,U,U),abi_w8l7(U,U,U);
static F fs[]={base,w4l4,w8l4,w8l6,w8l7};
static A as[]={abi_w4l4,abi_w8l4,abi_w8l6,abi_w8l7};
static U state=0xd98b8c729f32aa21ull;
static U rnd(void){state^=state<<13;state^=state>>7;return state^=state<<17;}
static U oracle(U n,U x,U a){U s=0;for(U i=0;i<n;i++,x+=a)s^=x;return s;}
static U now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (U)t.tv_sec*1000000000+t.tv_nsec;}
static volatile U sink;
int main(void){
    if(!__builtin_cpu_supports("avx2")||!__builtin_cpu_supports("avx512f")) return 77;
    int count=0;
    for(int i=0;i<2500;i++){
        U n=i<128?i:i<256?32768-(i-128):rnd()%40000,x=rnd(),a=rnd();
        switch(i%8){case 0:a=0;break;case 1:a=1ull<<(i%64);break;case 2:a=-(1ull<<(i%64));break;case 3:a=22;break;case 4:a=-3ull;break;default:break;}
        U want=oracle(n,x,a);
        for(int j=0;j<5;j++){U got=fs[j](n,x,a);if(got!=want){printf("FAIL %d %llu %llx %llx %llx %llx\n",j,(unsigned long long)n,(unsigned long long)x,(unsigned long long)a,(unsigned long long)want,(unsigned long long)got);return 1;}count++;}
    }
    printf("S170_PROBE_ORACLE %d PASS\n",count);
    U x=0x9e3779b97f4a7c15ull;
    for(int i=0;i<1024;i++){
        x^=x<<13;x^=x>>7;x^=x<<17;
        U n=i<128?i:i<256?32768-i+128:256+(x%32513);
        U stride=(i%5==0)?0:(i%5==1)?22:(i%5==2)?-3ull:x;
        for(int j=0;j<4;j++) if(!as[j](n,x,stride)){printf("ABI_FAIL %d %d\n",i,j);return 1;}
    }
    puts("S170_PROBE_ABI 4096 PASS");
    U ns[]={256,1024,4096,8192,16384,20000,32749};
    for(int k=0;k<7;k++){
        U n=ns[k];
        for(int round=0;round<11;round++){
            int order[]={0,1,2,3,4};
            for(int j=4;j>0;j--){int p=rnd()%(j+1),v=order[j];order[j]=order[p];order[p]=v;}
            for(int j=0;j<5;j++){
                int p=order[j];U sum=0,start=now();
                for(U i=0;i<1000;i++) sum^=fs[p](n,0x5abcdedafe123456ull+i,0x9e3779b97f4a7c15ull);
                U end=now();sink=sum;
                if(round>=3) printf("S170_PROBE_RAW %llu %d %llu\n",(unsigned long long)n,p,(unsigned long long)(end-start));
            }
        }
    }
    return 0;
}
