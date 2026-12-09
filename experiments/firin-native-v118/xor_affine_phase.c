/* Restricted XOR-affine phase lifting; standalone diagnostic. */
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#define H (UINT64_C(1)<<63)
#define L UINT64_C(15)
typedef struct {uint64_t i,t;unsigned status;} State;
typedef struct {uint64_t a,b,c,d;} Map;
static uint64_t step(uint64_t t,uint64_t i,uint64_t m,uint64_t k){return (t^k)*m+i;}
static State direct(uint64_t n,State s,uint64_t m,uint64_t k){while(s.i<n){s.t=step(s.t,s.i,m,k);s.i++;}return s;}
static Map compose(Map a,Map b){return (Map){a.a*b.a,a.a*b.b+a.b,a.a*b.c+a.b*b.d+a.c,a.d+b.d};}
static Map power(Map a,uint64_t n){Map r={1,0,0,0};while(n){if(n&1)r=compose(a,r);n>>=1;if(n)a=compose(a,a);}return r;}
static State candidate(uint64_t n,State s,uint64_t m,uint64_t k){
    if(s.i>=n)return s;
    if(k&~(H|L)){s.status=1;return s;}
    /* Brent detection on 256 low-state/counter phase pairs. */
    unsigned anchor=(unsigned)((s.t&L)*16+(s.i&L)),p=1,len=0;
    while(s.i<n){
        s.t=step(s.t,s.i,m,k);s.i++;len++;
        unsigned state=(unsigned)((s.t&L)*16+(s.i&L));
        if(state==anchor){
            uint64_t q=(n-s.i)/len;
            if(q){Map a={1,0,0,0};uint64_t t=s.t&L,i=s.i&L;
                for(unsigned j=0;j<len;j++){
                    uint64_t delta=(t^(k&L))-t+(k&H);
                    a=compose((Map){m,1,m*delta,1},a);
                    t=step(t,i,m,k)&L;i=(i+1)&L;
                }
                assert(t==(s.t&L)&&i==(s.i&L));
                a=power(a,q);s.t=a.a*s.t+a.b*s.i+a.c;s.i+=a.d;
            }
            break;
        }
        if(len==p){anchor=state;p*=2;len=0;}
    }
    return direct(n,s,m,k);
}
/* Independent 16-phase map binary lifting with full 3x3 matrices. */
typedef struct {uint64_t x[3][3];unsigned next;} Lift;
static Lift mul(Lift a,Lift b){Lift c={0};c.next=a.next;for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)for(unsigned k=0;k<3;k++)c.x[i][j]+=a.x[i][k]*b.x[k][j];return c;}
static State oracle(uint64_t n,State s,uint64_t m,uint64_t k){
    if(s.i>=n)return s;
    if(k&~(H|L)){s.status=1;return s;}
    Lift a[16],b[16];
    for(unsigned j=0;j<16;j++){
        Lift p={{{1,0,0},{0,1,0},{0,0,1}},0};uint64_t t=j,i=s.i&L;
        for(unsigned x=0;x<16;x++){
            Lift f={{{m,1,((t^k)-t)*m},{0,1,1},{0,0,1}},0};p=mul(f,p);t=step(t,i,m,k)&L;i=(i+1)&L;
        }
        p.next=(unsigned)t;a[j]=p;
    }
    uint64_t q=(n-s.i)/16;
    while(q){if(q&1){Lift p=a[s.t&L];uint64_t t=p.x[0][0]*s.t+p.x[0][1]*s.i+p.x[0][2];s.i=p.x[1][0]*s.t+p.x[1][1]*s.i+p.x[1][2];s.t=t;}
        q>>=1;if(q){for(unsigned j=0;j<16;j++)b[j]=mul(a[a[j].next],a[j]);for(unsigned j=0;j<16;j++)a[j]=b[j];}}
    return direct(n,s,m,k);
}
static uint64_t seed=UINT64_C(0x65b42a96fa0d2183);
static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
static void eq(State a,State b){assert(a.i==b.i&&a.t==b.t&&a.status==b.status);}
int main(void){
    const uint64_t ms[]={0,1,2,3,5,7,9,45,81,65536,H,UINT64_MAX,1099511628211ULL};
    unsigned shortc=0,wide=0,split=0,guard=0;
    for(unsigned j=0;j<sizeof(ms)/sizeof(*ms);j++)for(unsigned z=0;z<32;z++){
        uint64_t m=ms[j],k=(z&15)|(z>=16?H:0);
        for(unsigned x=0;x<128;x++){State s={rnd(),rnd(),0};uint64_t n=s.i>UINT64_MAX-x?UINT64_MAX:s.i+x;eq(candidate(n,s,m,k),direct(n,s,m,k));shortc++;}
        for(unsigned x=0;x<16;x++){State s={rnd()&65535,rnd(),0};uint64_t n=UINT64_MAX-(rnd()&65535),mid=s.i+(n-s.i)/2;State v=candidate(n,s,m,k);eq(v,oracle(n,s,m,k));wide++;eq(candidate(n,candidate(mid,s,m,k),m,k),v);split++;}
    }
    for(unsigned j=4;j<63;j++){State s={0,rnd(),0},e=s;e.status=1;eq(candidate(100,s,45,UINT64_C(1)<<j),e);guard++;}
    printf("R09_XOR_AFFINE_NATIVE direct=%u wide=%u split=%u guard=%u PASS\n",shortc,wide,split,guard);
}
