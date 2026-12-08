/* Independent native GF(2) kernel experiment, not compiler integration.
 * Build-time/runtime caller supplies precomputed columns for each exponent bit.
 * ctz is only invoked for nonzero inputs. */
#include <stdint.h>
uint64_t gf2_jump(const uint64_t *powers,uint64_t n,uint64_t x){
    while(n){
        unsigned bit=(unsigned)__builtin_ctzll(n);n&=n-1;
        const uint64_t *col=powers+64*bit;uint64_t y=0;
        while(x){unsigned j=(unsigned)__builtin_ctzll(x);y^=col[j];x&=x-1;}
        x=y;
    }
    return x;
}
