/* R08 standalone left-to-right Cayley-Hamilton recurrence proof.
 * No emitter or scored benchmark claim. All arithmetic is uint64_t. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef struct {uint64_t u,v;} Pair;
typedef struct {uint64_t a,b,c;} State;
typedef struct {uint64_t a[3][3];} Matrix;
static Pair power(uint64_t n,uint64_t tr,uint64_t det){
    if(!n)return (Pair){0,1};
    Pair r={1,0};
    for(int j=62-__builtin_clzll(n);j>=0;j--){
        uint64_t uu=r.u*r.u,uv=r.u*r.v,vv=r.v*r.v;
        r=(Pair){tr*uu+2*uv,vv-det*uu};
        if((n>>j)&1)r=(Pair){tr*r.u+r.v,0-det*r.u};
    }
    return r;
}
static State candidate(uint64_t n,State s,int fib){
    if(!n)return s;
    Pair p=power(n,fib?1:9,fib?UINT64_MAX:15);
    if(fib){uint64_t a=(p.u+p.v)*s.a+p.u*s.b,b=p.u*s.a+p.v*s.b;return (State){a,b,b};}
    uint64_t x=s.a+4,y=s.b-1;
    return (State){p.u*(3*x+y)+p.v*x-4,p.u*(3*x+6*y)+p.v*y+1,s.c};
}
static State direct(uint64_t n,State s,int fib){
    while(n--){if(fib){s.c=s.a;s.a+=s.b;s.b=s.c;}else{s.a=3*s.a+s.b+7;s.b=5*s.b+s.a;}}
    return s;
}
static Matrix multiply(Matrix a,Matrix b){Matrix c={0};for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)for(unsigned k=0;k<3;k++)c.a[i][j]+=a.a[i][k]*b.a[k][j];return c;}
static State oracle(uint64_t n,State s,int fib){
    if(!n)return s;
    Matrix p=fib?(Matrix){{{1,1,0},{1,0,0},{0,0,1}}}:(Matrix){{{3,1,7},{3,6,7},{0,0,1}}};
    uint64_t x=s.a,y=s.b;
    while(n){if(n&1){uint64_t a=p.a[0][0]*x+p.a[0][1]*y+p.a[0][2];y=p.a[1][0]*x+p.a[1][1]*y+p.a[1][2];x=a;}n>>=1;if(n)p=multiply(p,p);}
    return (State){x,y,fib?y:s.c};
}
static uint64_t seed=UINT64_C(0xa819cf329ba27e15);
static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
static State sample(void){State s;s.a=rnd();s.b=rnd();s.c=rnd();return s;}
static void equal(State a,State b){assert(a.a==b.a&&a.b==b.b&&a.c==b.c);}
int main(void){
    unsigned small=0,wide=0,split=0,edge=0;
    for(int fib=0;fib<2;fib++){
        for(unsigned j=0;j<8192;j++){State s=sample();uint64_t n=j%257;equal(candidate(n,s,fib),direct(n,s,fib));small++;}
        for(unsigned j=0;j<4096;j++){State s=sample();uint64_t n=rnd(),k=n/2;State a=candidate(n,s,fib);equal(a,oracle(n,s,fib));wide++;equal(candidate(n-k,candidate(k,s,fib),fib),a);split++;}
        for(unsigned j=0;j<64;j++)for(int d=-1;d<=1;d++){uint64_t n=(UINT64_C(1)<<j)+(uint64_t)d;State s=sample();equal(candidate(n,s,fib),oracle(n,s,fib));edge++;}
        State s=sample();equal(candidate(UINT64_MAX,s,fib),oracle(UINT64_MAX,s,fib));edge++;
    }
    printf("R08_CAYLEY_NATIVE direct=%u wide=%u split=%u edges=%u PASS\n",small,wide,split,edge);
    return 0;
}
