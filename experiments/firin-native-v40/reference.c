/* C17 and C++20: identical arithmetic, same body boundaries as Fırın.
 * Raw syscall clock, unsigned modulo 2^64, independent result output. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <stdint.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <time.h>
#include <stdlib.h>
#ifndef CASE
#define CASE 0
#endif
typedef uint64_t U;
typedef struct { U a,b,c,d,e,f,l; } Coeff;
typedef struct { U alpha,beta,gamma,delta; } Power;
static Power power(U n){
    Coeff m={3,1,0,3,1,0,1};Power p={1,0,0,0};U r=0;
    while(n){
        if(n&1){
            p.gamma+=m.d*p.alpha;p.delta+=m.d*p.beta+m.e*r+m.f;
            p.alpha*=m.a;p.beta=m.a*p.beta+m.b*r+m.c;r+=m.l;
        }
        n>>=1;
        if(n){Coeff next={m.a*m.a,m.b+m.a*m.b,m.c+m.a*m.c+m.b*m.l,m.d+m.d*m.a,2*m.e+m.d*m.b,2*m.f+m.d*m.c+m.e*m.l,2*m.l};m=next;}
    }
    return p;
}
static U stamp(void){
    struct timespec ts;if(syscall(SYS_clock_gettime,CLOCK_MONOTONIC_RAW,&ts)!=0)exit(77);
    return (U)ts.tv_sec*1000000000ULL+(U)ts.tv_nsec;
}
__attribute__((noinline)) static U kernel(U n,U a,U b,U c,U d){
    U t=0;
    if(CASE==0||CASE==1){
        Power p=power(n);U s=3ULL*4096*4095/2+4096*n;
        t=p.gamma*s+4096*p.delta;
        if(CASE==1)for(U i=0;i<4096;i++)t=(t^(p.alpha*(i*3+n)+p.beta))*1099511628211ULL;
    }else if(CASE==2){
        for(U i=0;i<n;i++){t+=a;t^=b;a+=b;b=a-b;}
    }else if(CASE==3){
        for(U i=0;i<n;i++)t=(t^(((123ULL*7+456)%997)*3+5))*3+i;
    }else if(CASE==4){
        for(U i=0;i<n;i++)t=(t^((13ULL*19+17)*(13+19+11)))*3+i;
    }else if(CASE==6){
        U k=a*b;for(U i=0;i<n;i++)t=(t^k)*3+i;
    }else if(CASE==7){
        for(U i=0;i<n;i++){U k=a*b;t=k+(k^t);a++;}
    }else if(CASE==8){
        for(U i=0;i<n;i++){t^=a*b+c*d;a++;c++;}
    }else if(CASE==9||CASE==10){
        t=7;for(U i=0;i<n;i++)t=(t^a)*(CASE==9?45:81)+i;
    }else t=n;
    return t;
}
int main(void){
    U n,a=0,b=0,c=0,d=0;if(read(0,&n,8)!=8)return 74;
    if((CASE==2||CASE==6||CASE==7||CASE==8||CASE==9||CASE==10)&&read(0,&a,8)!=8)return 74;
    if((CASE==2||CASE==6||CASE==7||CASE==8)&&read(0,&b,8)!=8)return 74;
    if(CASE==8&&(read(0,&c,8)!=8||read(0,&d,8)!=8))return 74;
#ifndef ORDINARY
    U start=stamp();
#endif
    __asm__ volatile("" : "+r"(n),"+r"(a),"+r"(b),"+r"(c),"+r"(d) : : "memory");
    U result=kernel(n,a,b,c,d);
    __asm__ volatile("" : "+r"(result) : : "memory");
    #ifdef ORDINARY
    return write(1,&result,8)==8?0:74;
    #else
    U elapsed=stamp()-start,out[2]={result,elapsed};
    return write(1,out,16)==16?0:74;
    #endif
}
