#include <stdint.h>
#include <unistd.h>
typedef struct { uint64_t v[4][4]; } Mat;
static Mat product(Mat a,Mat b){
    Mat r={0};for(unsigned i=0;i<4;i++)for(unsigned j=0;j<4;j++)for(unsigned k=0;k<4;k++)r.v[i][j]+=a.v[i][k]*b.v[k][j];return r;
}
static Mat power(uint64_t n){
    Mat m={{{3,1,0,0},{0,1,0,1},{3,1,1,0},{0,0,0,1}}},r={{{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}}};
    while(n){if(n&1)r=product(r,m);n>>=1;if(n)m=product(m,m);}return r;
}
int main(void){
    uint64_t rounds;if(read(0,&rounds,8)!=8)return 74;
    Mat m=power(rounds);uint64_t initial=UINT64_C(3)*4096*4095/2+4096*rounds;
    uint64_t total=m.v[2][0]*initial+4096*m.v[2][3];
    return write(1,&total,8)==8?0:74;
}
