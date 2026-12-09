#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,out;uint32_t x=1,a=1664525,b=1013904223;if(read(0,&n,8)!=8)return 74;
#ifdef CLOSED
for(uint64_t k=n;k;k>>=1){if(k&1)x=a*x+b;b=a*b+b;a=a*a;}
#else
for(uint64_t i=0;i<n;i++)x=x*a+b;
#endif
out=x;return write(1,&out,8)==8?0:74;}
