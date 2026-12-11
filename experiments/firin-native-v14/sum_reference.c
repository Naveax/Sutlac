#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,x=1;if(read(0,&n,8)!=8)return 74;
#ifdef CLOSED
if(n)x+=UINT64_C(7)*(n>>1)*((n-1)|1)+UINT64_C(3)*n;
#else
for(uint64_t i=0;i<n;i++)x+=i*7+3;
#endif
return write(1,&x,8)==8?0:74;}
