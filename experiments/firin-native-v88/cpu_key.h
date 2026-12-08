#ifndef FIRIN_V88_CPU_KEY
#define FIRIN_V88_CPU_KEY
#include <stdint.h>
#include <cpuid.h>
static inline void v88_cpu_key(uint64_t k[7]){
    unsigned a=0,b=0,c=0,d=0;
    __get_cpuid(0,&a,&b,&c,&d);k[0]=b;k[1]=c;k[2]=d;
    a=b=c=d=0;__get_cpuid(1,&a,&b,&c,&d);k[3]=a;k[4]=c;
    k[5]=0;k[6]=0;
    if(c&(1u<<27)){unsigned lo,hi;__asm__ volatile("xgetbv":"=a"(lo),"=d"(hi):"c"(0));k[6]=((uint64_t)hi<<32)|lo;}
    if(__get_cpuid_max(0,0)>=7){__cpuid_count(7,0,a,b,c,d);k[5]=b;}
}
#endif
