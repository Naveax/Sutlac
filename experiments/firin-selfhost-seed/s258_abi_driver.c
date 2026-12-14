/* Independent test harness, not part of STC runtime. */
#include <stdint.h>
#include <stdio.h>
extern unsigned probe(uint64_t n,uint64_t i,uint64_t x,uint64_t *out);
int main(void) {
    uint64_t in[3], out[2];
    for (;;) {
        size_t got=fread(in,1,sizeof(in),stdin);
        if (got==0 && feof(stdin)) return 0;
        if (got!=sizeof(in)) return 65;
        out[1]=probe(in[0],in[1],in[2],&out[0]);
        if (fwrite(out,sizeof(uint64_t),2,stdout)!=2) return 74;
    }
}
