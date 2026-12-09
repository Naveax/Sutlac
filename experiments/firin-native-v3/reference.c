#include <stdint.h>
#include <unistd.h>
#ifdef NOINLINE
__attribute__((noinline))
#endif
static uint64_t mix(uint64_t a,uint64_t b){return a^b;}
int main(void){uint64_t n,x=1;if(read(0,&n,8)!=8)return 74;for(uint64_t i=0;i<n;i++)x=mix(x,i)*UINT64_C(6364136223846793005)+1;return write(1,&x,8)==8?0:74;}
