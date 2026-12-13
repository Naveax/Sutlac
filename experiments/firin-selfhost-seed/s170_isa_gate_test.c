/* Test-only feature-policy oracle; never execute optional ISA in this binary. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <cpuid.h>
extern unsigned s170_isa_detect(void);
static unsigned policy(unsigned max,unsigned c,unsigned b,uint64_t x){
    if(max<7 || (c&0x1c000000u)!=0x1c000000u || (x&6)!=6) return 0;
    return ((b>>5)&1u) | (((x&0xe6)==0xe6 && (b&(1u<<16)))?2u:0u);
}
static unsigned independent(unsigned max,unsigned c,unsigned b,uint64_t x){
    unsigned avx=max>=7 && (c>>26&1) && (c>>27&1) && (c>>28&1) && (x>>1&1) && (x>>2&1);
    unsigned zmm=(x>>5&1) && (x>>6&1) && (x>>7&1);
    return (avx && (b>>5&1)) + 2*(avx && zmm && (b>>16&1));
}
int main(void){
    unsigned count=0;
    for(unsigned max=0;max<9;max++) for(unsigned c=0;c<8;c++)
      for(unsigned b=0;b<4;b++) for(unsigned x=0;x<256;x++){
        unsigned ecx=c<<26,ebx=((b&1)<<5)|((b&2)<<15);
        assert(policy(max,ecx,ebx,x)==independent(max,ecx,ebx,x));
        count++;
      }
    unsigned max=__get_cpuid_max(0,0),a=0,b=0,c=0,d=0,l7=0;
    uint64_t x=0;
    if(max>=1){__cpuid(1,a,b,c,d);if((c&0x1c000000u)==0x1c000000u){unsigned lo,hi;__asm__ volatile("xgetbv":"=a"(lo),"=d"(hi):"c"(0));x=((uint64_t)hi<<32)|lo;}}
    if(max>=7){unsigned e,f,g;__cpuid_count(7,0,e,l7,f,g);}
    unsigned actual=s170_isa_detect();
    assert(actual==policy(max,c,l7,x));
    assert((actual&1u)==(unsigned)!!__builtin_cpu_supports("avx2"));
    assert(!!(actual&2u)==!!__builtin_cpu_supports("avx512f"));
    printf("S170_ISA_GATE synthetic=%u native=3 mask=%u PASS\n",count,actual);
    return 0;
}
