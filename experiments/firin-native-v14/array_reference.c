#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t rounds,total=0,a[4096];if(read(0,&rounds,8)!=8)return 74;
for(uint64_t i=0;i<4096;i++)a[i]=i*3+rounds;
for(uint64_t r=0;r<rounds;r++)for(uint64_t i=0;i<4096;i++){a[i]=a[i]*3+r;total+=a[i];}
return write(1,&total,8)==8?0:74;}
