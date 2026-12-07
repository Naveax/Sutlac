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
static U prefix_xor(U x){switch(x&3){case 0:return x;case 1:return 1;case 2:return x+1;default:return 0;}}
/* Same algebraic opportunity supplied to every rival, with generic fallback. */
static U closed_xor(U a,U d,U n){
    if(!n)return 0;
    if(!d)return (n&1)?a:0;
    if(d&(d-1)){
        U pos=0-d;
        if(pos&(pos-1)){U t=0;for(U i=0;i<n;i++){t^=a;a+=d;}return t;}
        a+=(n-1)*d;d=pos;
    }
    unsigned shift=(unsigned)__builtin_ctzll(d);U q=a>>shift;
    return ((prefix_xor(q+n-1)^prefix_xor(q-1))<<shift)^((n&1)?a&(d-1):0);
}
__attribute__((noinline)) static U kernel(U n,U a,U b,U c,U d,U e,U f,U g){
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
    }else if(CASE==11){t=n?n-1:7;}
    else if(CASE==12){t=7;for(U i=0;i<n;i++)t=(t^a)*1ULL+i;}
    else if(CASE==13){t=7;for(U i=0;i<n;i++)t=(t^a)*2ULL+i;}
    else if(CASE==14){t=7;for(U i=0;i<n;i++)t=(t^a)*4ULL+i;}
    else if(CASE==15){t=7;for(U i=0;i<n;i++)t=(t^a)*8ULL+i;}
    else if(CASE==16){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==17){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==18){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==19){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==20){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==21){t=7;for(U i=0;i<n;i++)t=(t^a)*7ULL+i;}
    else if(CASE==22){t=7;for(U i=0;i<n;i++)t=(t^a)*11ULL+i;}
    else if(CASE==23){t=7;for(U i=0;i<n;i++)t=(t^a)*13ULL+i;}
    else if(CASE==24){t=7;for(U i=0;i<n;i++)t=(t^a)*17ULL+i;}
    else if(CASE==25){t=7;for(U i=0;i<n;i++)t=(t^a)*19ULL+i;}
    else if(CASE==26){t=7;for(U i=0;i<n;i++)t=(t^a)*21ULL+i;}
    else if(CASE==27){t=7;for(U i=0;i<n;i++)t=(t^a)*37ULL+i;}
    else if(CASE==28){t=7;for(U i=0;i<n;i++)t=(t^a)*41ULL+i;}
    else if(CASE==29){t=7;for(U i=0;i<n;i++)t=(t^a)*73ULL+i;}
    else if(CASE==30){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;}}
    else if(CASE==31){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;}}
    else if(CASE==32){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;}}
    else if(CASE==33){t=7;for(U i=0;i<n;i++){t+=b;t^=b;}}
    else if(CASE==34){t=7;for(U i=0;i<n;i++){t+=b;t^=b;t*=b;t-=b;}}
    else if(CASE==35){t=7;for(U i=0;i<n;i++){t+=b;t^=b;t*=b;t-=b;t+=b;t^=b;t*=b;t-=b;}}
    else t=n;
    return t;
}
int main(void){
    static const unsigned args[]={0,0,2,0,0,0,2,2,4,1,1,1,1,1,1,1,4,4,4,4,4,1,1,1,1,1,1,1,1,1,7,7,7,2,2,2};
    U words[8]={0};for(unsigned i=0;i<=args[CASE];i++)if(read(0,&words[i],8)!=8)return 74;
    U n=words[0],a=words[1],b=words[2],c=words[3],d=words[4],e=words[5],f=words[6],g=words[7];
#ifndef ORDINARY
    U start=stamp();
#endif
    __asm__ volatile("" : "+r"(n),"+r"(a),"+r"(b),"+r"(c),"+r"(d),"+r"(e),"+r"(f),"+r"(g) : : "memory");
    U result=kernel(n,a,b,c,d,e,f,g);
    __asm__ volatile("" : "+r"(result) : : "memory");
    #ifdef ORDINARY
    return write(1,&result,8)==8?0:74;
    #else
    U elapsed=stamp()-start,out[2]={result,elapsed};
    return write(1,out,16)==16?0:74;
    #endif
}
