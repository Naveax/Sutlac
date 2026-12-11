#include <stdint.h>
#include <stdbool.h>
#include <unistd.h>
#ifdef NOINLINE
__attribute__((noinline))
#endif
static bool below(uint64_t a,uint64_t b){return a<b;}
int main(void){uint64_t n,x=1,total=0;if(read(0,&n,8)!=8)return 74;for(uint64_t i=0;i<n;i++){x=x*UINT64_C(2862933555777941757)+UINT64_C(3037000493);if(below(x,UINT64_C(9223372036854775808)))total+=x;else total^=x;}return write(1,&total,8)==8?0:74;}
