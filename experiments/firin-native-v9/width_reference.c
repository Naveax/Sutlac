#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,out;uint32_t x=1;if(read(0,&n,8)!=8)return 74;for(uint64_t i=0;i<n;i++)x=x*UINT32_C(1664525)+UINT32_C(1013904223);out=x;return write(1,&out,8)==8?0:74;}
