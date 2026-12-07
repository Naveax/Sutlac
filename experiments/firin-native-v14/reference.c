#include <stdint.h>
#include <unistd.h>
#ifdef NOINLINE
#define ATTR __attribute__((noinline))
#else
#define ATTR
#endif
static ATTR uint64_t mix(uint64_t a,uint64_t b){return a^b;}
static ATTR uint64_t step(uint64_t a,uint64_t b){return mix(a,b)*UINT64_C(6364136223846793005)+1;}
static ATTR uint64_t work(uint64_t n){uint64_t x=1;for(uint64_t i=0;i<n;i++)x=step(x,i);return x;}
int main(void){uint64_t n;if(read(0,&n,8)!=8)return 74;uint64_t x=work(n);return write(1,&x,8)==8?0:74;}
