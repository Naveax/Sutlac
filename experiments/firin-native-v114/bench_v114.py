"""Same-host general GF2 candidate versus direct SÜTLAÇ and independently
generated forward matrix reference. Large exponents omit infeasible direct runs."""
import json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
from test_v114 import build,pack,powers,oracle,source,FIXED,MASK,FLAGS
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from final_bench import stats,compile_one
from support import run,host,digest
def reference(p,mat):
    text='#define _GNU_SOURCE\n#include <stdint.h>\n#include <unistd.h>\n#include <sys/syscall.h>\n#include <time.h>\n#include <stdlib.h>\n'
    text+='static const uint64_t T[64][64]={\n'+',\n'.join('{'+','.join(f'UINT64_C(0x{x:016x})' for x in row)+'}' for row in mat)+'};\n'
    text+='''
static uint64_t stamp(void){struct timespec ts;if(syscall(SYS_clock_gettime,CLOCK_MONOTONIC_RAW,&ts))exit(77);return (uint64_t)ts.tv_sec*1000000000ULL+ts.tv_nsec;}
int main(void){uint64_t n,i,x;if(read(0,&n,8)!=8||read(0,&i,8)!=8||read(0,&x,8)!=8)return 74;
uint64_t begin=stamp();__asm__ volatile("" : "+r"(n),"+r"(i),"+r"(x) :: "memory");
n=n>i?n-i:0;while(n){unsigned j=__builtin_ctzll(n);uint64_t y=0;while(x){unsigned k=__builtin_ctzll(x);y^=T[j][k];x&=x-1;}x=y;n&=n-1;}
__asm__ volatile("" : "+r"(x) :: "memory");uint64_t out[2]={x,stamp()-begin};return write(1,out,16)==16?0:74;}
'''
    path=p/'ref.c';path.write_text(text);return path
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(114115);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc';env=dict(os.environ)
        for shape in (0,1,2,4,6,7,8,9,10,11):
            ops=FIXED[shape];mat=powers(ops);src.write_text(source(ops,False));ref=reference(p,mat)
            bins={k:p/k for k in ('direct','general','gcc','clang')}
            commands={'direct':[old,src,'-o',bins['direct'],'--no-opt','--bench-kernel'],
                      'general':[cc,src,'-o',bins['general'],'--gf2-general-v114','--bench-kernel'],
                      **{k:[k,'-O3','-march=native','-std=c17',ref,'-o',bins[k]] for k in ('gcc','clang')}}
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:ct[k].append(compile_one(commands[k],bins[k],env))
            meta={k:{'bytes':bins[k].stat().st_size,'sha256':digest(bins[k]),'compile_ns':stats(ct[k])} for k in bins}
            for n in (0,1,64,65,1024,32749,1048576,1<<40,1<<63,MASK):
                data=pack((n,0,x:=rng.getrandbits(64)));expected=pack((oracle(mat,n,x),))
                vals={k:[] for k in bins if k!='direct' or n<=1048576}
                for j in range(36):
                    order=list(vals);rng.shuffle(order)
                    for k in order:
                        v=run(bins[k],data,True,expected)
                        if j>=5:vals[k].append(v)
                row={'shape':shape,'n':str(n),'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'meta':meta,'raw':vals}
                rows.append(row);print('V114_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'rows':rows},indent=2))
if __name__=='__main__':main()
