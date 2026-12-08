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
/* Equivalent algorithmic opportunities, not deliberately slow scalar rivals. */
static U recurrence(U n,U key,U m){
    U t=7,i=0;
    if(!n)return t;
    if(!m)return n-1;
    if(!(m&1)){U cap=(64+__builtin_ctzll(m)-1)/__builtin_ctzll(m);if(n>cap){i=n-cap;t=0;}}
    else if(n>=128&&(key==0||key==(1ULL<<63))){
        U a=m,b=1,c=key,l=1,count=n;
        while(count){if(count&1){t=a*t+b*i+c;i+=l;}count>>=1;if(count){c=a*c+b*l+c;b=a*b+b;a*=a;l+=l;}}
        return t;
    }
    for(;i<n;i++)t=(t^key)*m+i;
    return t;
}
static U hash_cell(U n,U key,U m){
    U t=7;if(!n)return t;if(!m)return 0;if(m==1)return t^((n&1)?key:0);
    if(!(m&1)){U cap=(64+__builtin_ctzll(m)-1)/__builtin_ctzll(m);if(n>cap){n=cap;t=0;}}
    else if(n>=128&&(key==0||key==(1ULL<<63))){if(n&1)t^=key;while(n){if(n&1)t*=m;m*=m;n>>=1;}return t;}
    for(U i=0;i<n;i++)t=(t^key)*m;return t;
}
static U floor_parity(U n,U m,U a,U b){
    U p=0;for(;;){if(a>=m){p^=((n>>1)&1)&((a/m)&1);a%=m;}if(b>=m){p^=(n&1)&((b/m)&1);b%=m;}
        __uint128_t y=(__uint128_t)a*n+b;if(y<m)return p;n=(U)(y/m);b=(U)(y%m);U z=m;m=a;a=z;}
}
static U general_xor(U n,U a,U d){
    if(n<1048576){U t=0;for(U i=0;i<n;i++)t^=a+i*d;return t;}
    U result=0;for(U bit=1;bit;bit<<=1)if(floor_parity(n,bit,d,a))result|=bit;return result;
}
static U cell_reduce(U n,U v,unsigned op){
    if(op==0)return 7+n*v;
    if(op==1)return 7-n*v;
    if(op==2)return 7^((n&1)?v:0);
    U t=7;while(n){if(n&1)t*=v;v*=v;n>>=1;}return t;
}
static U array_reduce(U n,U x,U y,U length,int is_xor){
    if(n>length)exit(75);
    if(!is_xor){U tri=(n&1)?n*(n>>1):(n>>1)*(n-1);return 7+n*y+x*tri;}
    return 7^general_xor(n,y,x);
}
/* Give rival implementations the same algebraic shortcuts. */
static U runtime_mod(U n,U a,U m){
    U t=7;if(!n)return t;
    if(m==1)return 0;
    if((m&(m-1))==0){for(U i=0;i<n;i++)t=((t^a)+i)&(m-1);return t;}
    for(U i=0;i<n;i++)t=((t^a)+i)%m;
    return t;
}
static U affine_power(U n,U t,U a,U b){
    while(n){if(n&1)t=t*a+b;b=b*a+b;a*=a;n>>=1;}return t;
}
/* V90: rivals get the same symbolic-memory and recurrence opportunities. */
static U virtual_mem(U n,U a,U b,U c,U e,U f,unsigned count){
    U value=c,next=a==b?f:c;
    for(unsigned j=0;j<count;j++){n=(n+value)^value;n+=e;n^=next;value=next;}
    return n;
}
static U fib_jump(U n,U a,U b){
    if(n<=8){while(n--){U old=a;a+=b;b=old;}return a;}
    U p=1,q=0;
    while(n){if(n&1){U x=(p+q)*a+p*b;b=p*a+q*b;a=x;}n>>=1;
        if(n){U pp=p*(p+2*q),qq=p*p+q*q;p=pp;q=qq;}}
    return a;
}
static U coupled_jump(U n,U a,U b){
    U p=3,q=1,r=3,s=6,u=7,v=7;
    while(n){if(n&1){U x=p*a+q*b+u;b=r*a+s*b+v;a=x;}n>>=1;
        if(n){U pp=p*p+q*r,qq=p*q+q*s,rr=r*p+s*r,ss=r*q+s*s,uu=p*u+q*v+u,vv=r*u+s*v+v;p=pp;q=qq;r=rr;s=ss;u=uu;v=vv;}}
    return a;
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
        t=recurrence(n,a,CASE==9?45:81);
    }else if(CASE==11){t=n?n-1:7;}
    else if(CASE==12){t=recurrence(n,a,1ULL);}
    else if(CASE==13){t=recurrence(n,a,2ULL);}
    else if(CASE==14){t=recurrence(n,a,4ULL);}
    else if(CASE==15){t=recurrence(n,a,8ULL);}
    else if(CASE==16){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==17){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==18){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==19){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==20){t=closed_xor(a*b+c*d,b+d,n);}
    else if(CASE==21){t=recurrence(n,a,7ULL);}
    else if(CASE==22){t=recurrence(n,a,11ULL);}
    else if(CASE==23){t=recurrence(n,a,13ULL);}
    else if(CASE==24){t=recurrence(n,a,17ULL);}
    else if(CASE==25){t=recurrence(n,a,19ULL);}
    else if(CASE==26){t=recurrence(n,a,21ULL);}
    else if(CASE==27){t=recurrence(n,a,37ULL);}
    else if(CASE==28){t=recurrence(n,a,41ULL);}
    else if(CASE==29){t=recurrence(n,a,73ULL);}
    else if(CASE==30){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;}}
    else if(CASE==31){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;}}
    else if(CASE==32){t=a;for(U i=0;i<n;i++){t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;t+=b;t^=c;t*=d;t-=e;t+=f;t^=g;}}
    else if(CASE==33){t=7;for(U i=0;i<n;i++){t+=b;t^=b;}}
    else if(CASE==34){t=7;for(U i=0;i<n;i++){t+=b;t^=b;t*=b;t-=b;}}
    else if(CASE==35){t=7;for(U i=0;i<n;i++){t+=b;t^=b;t*=b;t-=b;t+=b;t^=b;t*=b;t-=b;}}
    else if(CASE==36){t=recurrence(n,a,6ULL);}
    else if(CASE==37){t=recurrence(n,a,10ULL);}
    else if(CASE==38){t=recurrence(n,a,12ULL);}
    else if(CASE==39){t=recurrence(n,a,16ULL);}
    else if(CASE==40){t=recurrence(n,a,24ULL);}
    else if(CASE==41){t=recurrence(n,a,256ULL);}
    else if(CASE==42){t=recurrence(n,a,65536ULL);}
    else if(CASE==43){t=recurrence(n,a,4294967296ULL);}
    else if(CASE==44){t=recurrence(n,a,9223372036854775808ULL);}
    else if(CASE==45){t=recurrence(n,a,18446744073709551614ULL);}
    else if(CASE==46){t=recurrence(n,a,1ULL);}
    else if(CASE==47){t=recurrence(n,a,3ULL);}
    else if(CASE==48){t=recurrence(n,a,7ULL);}
    else if(CASE==49){t=recurrence(n,a,45ULL);}
    else if(CASE==50){t=recurrence(n,a,81ULL);}
    else if(CASE==51){t=recurrence(n,a,45ULL);}
    else if(CASE==52){t=hash_cell(n,b,1099511628211ULL);}
    else if(CASE==53){t=hash_cell(n,b,1099511628211ULL);}
    else if(CASE==54){t=hash_cell(n,b,1099511628211ULL);}
    else if(CASE==55){t=hash_cell(n,b,45ULL);}
    else if(CASE==56){t=hash_cell(n,b,45ULL);}
    else if(CASE==57){t=hash_cell(n,b,1ULL);}
    else if(CASE==58){t=hash_cell(n,b,6ULL);}
    else if(CASE==59){t=hash_cell(n,b,24ULL);}
    else if(CASE==60){t=hash_cell(n,b,0ULL);}
    else if(CASE==61){t=general_xor(n,a*b+c*d,b+d);}
    else if(CASE==62){t=general_xor(n,a*b+c*d,b+d);}
    else if(CASE==63){t=general_xor(n,a*b+c*d,b+d);}
    else if(CASE==64){t=7;for(U i=0;i<n;i++){t=(t^a)*14ULL;t+=i;}}
    else if(CASE==65){t=7;for(U i=0;i<n;i++){t=(t^a)*22ULL;t+=i;}}
    else if(CASE==66){t=7;for(U i=0;i<n;i++){t=(t^a)*23ULL;t+=i;}}
    else if(CASE==67){t=7;for(U i=0;i<n;i++){t=(t^a)*26ULL;t+=i;}}
    else if(CASE==68){t=7;for(U i=0;i<n;i++){t=(t^a)*29ULL;t+=i;}}
    else if(CASE==69){t=7;for(U i=0;i<n;i++){t=(t^a)*33ULL;t+=i;}}
    else if(CASE==70){t=7;for(U i=0;i<n;i++){t=(t^a)*38ULL;t+=i;}}
    else if(CASE==71){t=7;for(U i=0;i<n;i++){t=(t^a)*39ULL;t+=i;}}
    else if(CASE==72){t=7;for(U i=0;i<n;i++){t=(t^a)*42ULL;t+=i;}}
    else if(CASE==73){t=7;for(U i=0;i<n;i++){t=(t^a)*43ULL;t+=i;}}
    else if(CASE==74){t=7;for(U i=0;i<n;i++){t=(t^a)*49ULL;t+=i;}}
    else if(CASE==75){t=7;for(U i=0;i<n;i++){t=(t^a)*74ULL;t+=i;}}
    else if(CASE==76){t=7;for(U i=0;i<n;i++){t=(t^a)*75ULL;t+=i;}}
    else if(CASE==77){t=7;for(U i=0;i<n;i++){t=(t^a)*77ULL;t+=i;}}
    else if(CASE==78){t=cell_reduce(n,b,0);}
    else if(CASE==79){t=cell_reduce(n,b,1);}
    else if(CASE==80){t=cell_reduce(n,b,2);}
    else if(CASE==81){t=cell_reduce(n,b,3);}
    else if(CASE==82){t=array_reduce(n,a,b,127,0);}
    else if(CASE==83){t=array_reduce(n,a,b,127,1);}
    else if(CASE==84){t=array_reduce(n,a,b,512,0);}
    else if(CASE==85){t=array_reduce(n,a,b,512,1);}
    else if(CASE==86){t=array_reduce(n,a,b,2048,0);}
    else if(CASE==87){t=array_reduce(n,a,b,2048,1);}
    else if(CASE==88){t=array_reduce(n,a,b,4096,0);}
    else if(CASE==89){t=array_reduce(n,a,b,4096,1);}
    else if(CASE==90){t=n;for(U j=0;j<1;j++)t^=((a*b+c*d)^(e*f+g*n));}
    else if(CASE==91){t=n;for(U j=0;j<8;j++)t^=((a*b+c*d)^(e*f+g*n));}
    else if(CASE==92){t=n;for(U j=0;j<32;j++)t^=((a*b+c*d)^(e*f+g*n));}
    else if(CASE==93){t=n;for(U j=0;j<128;j++)t^=((a*b+c*d)^(e*f+g*n));}
    else if(CASE==94){t=n;for(U j=0;j<1;j++){t=((t+a)^b)*c-d+e;t^=f;t+=g;}}
    else if(CASE==95){t=n;for(U j=0;j<8;j++){t=((t+a)^b)*c-d+e;t^=f;t+=g;}}
    else if(CASE==96){t=n;for(U j=0;j<32;j++){t=((t+a)^b)*c-d+e;t^=f;t+=g;}}
    else if(CASE==97){t=n;for(U j=0;j<128;j++){t=((t+a)^b)*c-d+e;t^=f;t+=g;}}
    else if(CASE==98){t=virtual_mem(n,a,b,c,e,f,1);}
    else if(CASE==99){t=virtual_mem(n,a,b,c,e,f,8);}
    else if(CASE==100){t=virtual_mem(n,a,b,c,e,f,32);}
    else if(CASE==101){t=virtual_mem(n,a,b,c,e,f,128);}
    else if(CASE==102){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%3ULL;}
    else if(CASE==103){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%5ULL;}
    else if(CASE==104){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%6ULL;}
    else if(CASE==105){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%7ULL;}
    else if(CASE==106){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%9ULL;}
    else if(CASE==107){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%10ULL;}
    else if(CASE==108){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%257ULL;}
    else if(CASE==109){t=7;for(U i=0;i<n;i++)t=((t^a)+i)%65537ULL;}
    else if(CASE==110){t=runtime_mod(n,a,b);}
    else if(CASE==111){t=runtime_mod(n,a,b);}
    else if(CASE==112){t=runtime_mod(n,a,b);}
    else if(CASE==113){t=runtime_mod(n,a,b);}
    else if(CASE==114){t=affine_power(n,a,10ULL,0);}
    else if(CASE==115){t=affine_power(n,a,0ULL,0);}
    else if(CASE==116){t=affine_power(n,a,30ULL,UINT64_MAX-1);}
    else if(CASE==117){t=affine_power(n,a,5ULL,0);}
    else if(CASE==118){t=(a+b)*(32*n+496);}
    else if(CASE==119){t=32*n*n+992*n+10416-32*a*a;}
    else if(CASE==120){t=4*a*(32*n+496);}
    else if(CASE==121){t=(a+b)*(128*n+8128);}
    else if(CASE==122){t=fib_jump(n,a,b);}
    else if(CASE==123){t=coupled_jump(n,a,b);}
    else if(CASE>=124&&CASE<=126){U sum=7,xorv=11;for(U i=0;i<n;i++){U v=((i*i)^a)+b;sum+=v;xorv^=CASE==125?((i*i)^b)+a:v;}t=sum^xorv;}
    else if(CASE==127){t=7+8*n*a;}
    else if(CASE==128){t=7;if(n){t=affine_power(n-1,7+a,19,0);for(unsigned j=1;j<8;j++)t=affine_power(n,t,19,0);}}
    else if(CASE==129){t=(n+1)<<63;}
    else t=n;
    return t;
}
int main(void){
    static const unsigned args[]={0,0,2,0,0,0,2,2,4,1,1,1,1,1,1,1,4,4,4,4,4,1,1,1,1,1,1,1,1,1,7,7,7,2,2,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,4,4,4,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,7,7,7,7,7,7,7,7,7,7,7,7,1,1,1,1,1,1,1,1,2,2,2,2,1,1,1,1,2,2,2,2,2,2,2,2,2,1,1,1};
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
