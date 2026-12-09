#include <assert.h>
#include <stdio.h>
#include "ssa_workspace.h"
int main(void){
    FirinSsaSizes s;unsigned checks=0;
    for(size_t n=1;n<=8192;n++){
        for(size_t locals=0;locals<=9;locals++){
            size_t args=locals<4?locals:4;
            assert(firin_ssa_sizes(n,locals,args,&s));
            assert(s.blocks==n+1&&s.values==n*(locals+3)+locals+4);
            assert(s.preds==2*(n+1)+1);
            assert(s.uses==s.values*(args+2)+2*(n+1)*(locals+1));
            /* At most one block per instruction plus root, at most two
             * nodes per instruction, and at most locals+1 phis per block. */
            assert(s.values>2*n+n*(locals+1)+args+1);
            checks++;
        }
    }
    assert(!firin_ssa_sizes(0,9,4,&s)&&!s.blocks&&!s.values&&!s.preds&&!s.uses);checks++;
    assert(!firin_ssa_sizes(1,1,2,&s)&&!s.values);checks++;
    assert(!firin_ssa_sizes(SIZE_MAX,9,4,&s)&&!s.values);checks++;
    assert(!firin_ssa_sizes(1,SIZE_MAX,0,&s)&&!s.values);checks++;
    assert(!firin_ssa_sizes(SIZE_MAX/2,9,4,&s)&&!s.values);checks++;
    assert(!firin_ssa_sizes(UINT_MAX,9,4,&s)&&!s.values);checks++;
    size_t n=123;assert(!firin_size_add(SIZE_MAX,1,&n)&&n==123);checks++;
    assert(!firin_size_mul(SIZE_MAX,2,&n)&&n==123);checks++;
    assert(firin_size_mul(0,SIZE_MAX,&n)&&n==0);checks++;
    assert(firin_size_add(SIZE_MAX-1,1,&n)&&n==SIZE_MAX);checks++;
    printf("B01_SSA_WORKSPACE %u PASS\n",checks);return 0;
}
