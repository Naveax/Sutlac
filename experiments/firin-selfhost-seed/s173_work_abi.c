#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <sched.h>
extern unsigned s170_isa_detect(void);
extern int check172(uint64_t,uint64_t,uint64_t,unsigned);
int main(void){cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set)&&CPU_COUNT(&set)==1);if(s170_isa_detect()!=3){puts("ABI SKIP (no AVX512)");return 77;}uint64_t x=0xaabbccdd12345678ull;for(unsigned i=0;i<4096;i++){x^=x<<13;x^=x>>7;x^=x<<17;uint64_t n=i<1024?i:i<2048?32768-(i-1024):1024+x%31745;uint64_t a=i%5==0?0:i%5==1?22:i%5==2?-3ull:x;assert(check172(n,x,a,0));assert(check172(n,x,a,0x80000001u));assert(check172(n,x,a,0x100000u-1));assert(check172(n,x,a,0x80000002u));}puts("ZMM0-31 GP FRAME 16384 PASS");}
