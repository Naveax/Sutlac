#include <stdint.h>
#include <unistd.h>
#ifdef CLOSED
typedef struct { uint64_t v[4][4]; } Mat;
static Mat product(Mat a,Mat b){
    Mat r={0};for(unsigned i=0;i<4;i++)for(unsigned j=0;j<4;j++)for(unsigned k=0;k<4;k++)r.v[i][j]+=a.v[i][k]*b.v[k][j];return r;
}
static Mat power(uint64_t n){
    Mat m={{{3,1,0,0},{0,1,0,1},{3,1,1,0},{0,0,0,1}}},r={{{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}}};
    while(n){if(n&1)r=product(r,m);n>>=1;if(n)m=product(m,m);}return r;
}
#endif
int main(void){
    uint64_t rounds,total=0,a[4096];if(read(0,&rounds,8)!=8)return 74;
    for(uint64_t i=0;i<4096;i++)a[i]=i*3+rounds;
#ifdef CLOSED
    Mat m=power(rounds);
    for(unsigned i=0;i<4096;i++){uint64_t old=a[i];total+=m.v[2][0]*old+m.v[2][3];a[i]=m.v[0][0]*old+m.v[0][3];}
#else
    for(uint64_t r=0;r<rounds;r++)for(uint64_t i=0;i<4096;i++){a[i]=a[i]*3+r;total+=a[i];}
#endif
#ifdef STATE
    for(unsigned i=0;i<4096;i++)total=(total^a[i])*UINT64_C(1099511628211);
#endif
    return write(1,&total,8)==8?0:74;
}
