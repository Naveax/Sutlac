#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,x=1,total=0;if(read(0,&n,8)!=8)return 74;
#ifdef BRANCH
for(uint64_t i=0;i<n;i++){x=x*UINT64_C(2862933555777941757)+UINT64_C(3037000493);if(x<UINT64_C(9223372036854775808))total+=x;else total^=x;}
#elif defined(MODULO)
for(uint64_t i=0;i<n;i++)x=(x*33+17)%1000003;
total=x;
#else
for(uint64_t i=0;i<n;i++)x=(x^i)*UINT64_C(6364136223846793005)+1;
total=x;
#endif
return write(1,&total,8)==8?0:74;}
