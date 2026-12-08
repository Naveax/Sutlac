
#include <unistd.h>
#include <sys/syscall.h>
#include <time.h>
#include <stdlib.h>
typedef uint64_t U;
static U step(U x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static U inverse(U x){x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;return x;}
static U jump(U n,U x){
    if(n<=256){while(n--)x=step(x);return x;}
    U back=UINT64_MAX-n;
    if(back<=32){while(back--)x=inverse(x);return x;}
    const U (*table)[64]=FWD;
    if(__builtin_popcountll(back)<__builtin_popcountll(n)){n=back;table=INV;}
    while(n){unsigned i=__builtin_ctzll(n);U y=0;
        while(x){unsigned k=__builtin_ctzll(x);y^=table[i][k];x&=x-1;}
        x=y;n&=n-1;
    }return x;
}
static U stamp(void){struct timespec ts;if(syscall(SYS_clock_gettime,CLOCK_MONOTONIC_RAW,&ts))exit(77);return (U)ts.tv_sec*1000000000ULL+ts.tv_nsec;}
int main(void){U n,i,x;if(read(0,&n,8)!=8||read(0,&i,8)!=8||read(0,&x,8)!=8)return 74;
#ifndef ORDINARY
U begin=stamp();
#endif
__asm__ volatile("" : "+r"(n),"+r"(i),"+r"(x) :: "memory");
U y=jump(n>i?n-i:0,x);
__asm__ volatile("" : "+r"(y) :: "memory");
#ifdef ORDINARY
return write(1,&y,8)==8?0:74;
#else
U out[2]={y,stamp()-begin};return write(1,out,16)==16?0:74;
#endif
}
