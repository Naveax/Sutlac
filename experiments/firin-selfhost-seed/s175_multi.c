#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <sched.h>
typedef uint64_t U;
extern U cold(U,U,U,unsigned),cold_state(U,U,U,unsigned),batch_cached(U,U,U,U,unsigned);
static U oracle(U n,U x,U a){U y=0;for(U i=0;i<n;i++,x+=a)y^=x;return y;}
int main(void){cpu_set_t set;assert(!sched_getaffinity(0,sizeof set,&set));if(CPU_COUNT(&set)<2){puts("MULTI SKIP");return 77;}unsigned checks=0;for(unsigned n=1024;n<=32768;n+=127){U a=0x9e3779b97f4a7c15ull;unsigned initial=0x100000-n;assert(cold_state(n,1,a,initial)==0x80000001u);assert(cold(n,1,a,initial)==oracle(n,1,a));assert(cold_state(n,1,a,initial-1)==0xfffffu);assert(batch_cached(n,1,a,3,initial)==(oracle(n,1,a)^oracle(n,2,a)^oracle(n,3,a)));checks+=4;}printf("MULTI cpus=%d checks=%u PASS\n",CPU_COUNT(&set),checks);}
