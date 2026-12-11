"""Native STC-only arithmetic process benchmark. C/Rust are independent rivals,
not the FIRIN compiler. No V117 acceptance credit or body-only timing claim."""
import hashlib,json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_hash_intern import frame
from test_full_bootstrap_slice import lex_oracle
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
RIVALS=("gcc","clang","g++","clang++","rustc")
STC={
"branch":"if x<y\nset x=x+z\nelse\nset x=x^y\nend\nset y=y*17\nset z=z+1\n",
"chain":"set x=((x*17)+y)^z\nset y=y+3\nset z=z^x\n",
"dual":"set x=x*17+y\nset y=y*19+z\nset z=z^x\n",
}
C={
"branch":"if (x<y) x+=z; else x^=y; y*=17; z+=1;",
"chain":"x=((x*17)+y)^z; y+=3; z^=x;",
"dual":"x=x*17+y; y=y*19+z; z^=x;",
}
RUST={
"branch":"if x<y {x=x.wrapping_add(z);} else {x^=y;} y=y.wrapping_mul(17); z=z.wrapping_add(1);",
"chain":"x=x.wrapping_mul(17).wrapping_add(y)^z; y=y.wrapping_add(3); z^=x;",
"dual":"x=x.wrapping_mul(17).wrapping_add(y); y=y.wrapping_mul(19).wrapping_add(z); z^=x;",
}
def oracle(kind,n,x,y,z):
    for _ in range(n):
        if kind=="branch":
            x=((x+z)&MAX) if x<y else x^y
            y=y*17&MAX;z=(z+1)&MAX
        elif kind=="chain":
            x=((x*17+y)&MAX)^z;y=(y+3)&MAX;z^=x
        else:
            x=(x*17+y)&MAX;y=(y*19+z)&MAX;z^=x
    return 0,pack(x,y,z)
def main():
    bundle,parent,candidate=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:4])
    print("STC_HOME_HOME_ENV",json.dumps({"os":os.uname().sysname+" "+os.uname().release,"compilers":{k:subprocess.check_output([k,"--version"],text=True).splitlines()[0] for k in RIVALS},"samples":101,"warmup":5}),flush=True)
    rng=random.Random(0xB1279)
    cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
    wins=five=cases=calibration_wins=calibration_five=0
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for kind,body in STC.items():
            raw=("let n=input64\nlet x=input64\nlet y=input64\nlet z=input64\nlet i=0\nwhile i<n\n"+body+"set i=i+1\nend\nwrite64 x\nwrite64 y\nwrite64 z\nexit 0\n").encode()
            status,tok=run(bundle/"lexer",frame(raw));assert status==0 and tok==lex_oracle(raw)
            status,ir=run(bundle/"parser",tok);assert status==0
            paths={}
            for name,emitter in (("parent",parent),("firin",candidate)):
                status,b=run(emitter,ir);assert status==0 and b[:4]==b"\x7fELF"
                p=t/(kind+"-"+name);p.write_bytes(b);p.chmod(0o700);paths[name]=p
            print("STC_ARITH_PROVENANCE",json.dumps({"kind":kind,"source":raw.decode(),"source_sha256":hashlib.sha256(raw).hexdigest(),"parent_emitter_sha256":hashlib.sha256(parent.read_bytes()).hexdigest(),"candidate_emitter_sha256":hashlib.sha256(candidate.read_bytes()).hexdigest(),"elf":{k:{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size} for k,p in paths.items()},"compiler_implementation":"STC native bootstrap","stage0_in_timed_path":False}),flush=True)
            c=t/(kind+".c");r=t/(kind+".rs")
            c.write_text('#include <stdint.h>\n#include <stdio.h>\nint main(void){uint64_t a[4]; if(fread(a,8,4,stdin)!=4)return 74;uint64_t n=a[0],x=a[1],y=a[2],z=a[3];for(uint64_t i=0;i<n;++i){'+C[kind]+'}uint64_t out[3]={x,y,z};return fwrite(out,8,3,stdout)==3?0:74;}\n')
            r.write_text('use std::io::{self,Read,Write};fn main(){let mut a=[0u8;32];io::stdin().read_exact(&mut a).unwrap();let n=u64::from_le_bytes(a[0..8].try_into().unwrap());let mut x=u64::from_le_bytes(a[8..16].try_into().unwrap());let mut y=u64::from_le_bytes(a[16..24].try_into().unwrap());let mut z=u64::from_le_bytes(a[24..32].try_into().unwrap());for _ in 0..n{'+RUST[kind]+'}let mut out=io::stdout().lock();for v in [x,y,z]{out.write_all(&v.to_le_bytes()).unwrap();}}')
            for k in RIVALS:
                p=t/(kind+"-"+k);paths[k]=p
                if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",r,"-o",p]
                else:cmd=[k,"-O3","-march=native","-Wall","-Wextra","-Werror","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",c,"-o",p]
                q=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
                print("STC_ARITH_BUILD",json.dumps({"argv":[str(x) for x in cmd],"returncode":q.returncode,"stderr":q.stderr}),flush=True)
                if q.returncode and k in ("clang","clang++"):
                    errors=[l for l in q.stderr.splitlines() if "error:" in l]
                    if errors and all("invalid feature combination" in l and "avx10.1-256" in l and "avx10.1-512" in l and "-Winvalid-feature-combination" in l for l in errors):
                        cmd=[cmd[0],"-Wno-error=invalid-feature-combination",*cmd[1:]]
                        q=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
                        print("STC_ARITH_BUILD_RETRY",json.dumps({"argv":[str(x) for x in cmd],"returncode":q.returncode,"stderr":q.stderr}),flush=True)
                q.check_returncode()
            print("STC_HOME_HOME_RIVAL_ELFS",json.dumps({k:{"sha256":hashlib.sha256(paths[k].read_bytes()).hexdigest(),"bytes":paths[k].stat().st_size} for k in RIVALS}),flush=True)
            for n in (0,1,127,20000,32749,100000):
                for xyz in [(0,0,0),(MAX,MAX,MAX),(1<<63,1,3),tuple(rng.getrandbits(64) for _ in range(3))]:
                    data=pack(n,*xyz);want=oracle(kind,n,*xyz)
                    for k,p in paths.items():assert run(p,data)==want,(kind,n,k,xyz)
                    cases+=1
                xyz=tuple(rng.getrandbits(64) for _ in range(3));data=pack(n,*xyz);want=oracle(kind,n,*xyz)
                samples={k:[] for k in paths}
                for i in range(106):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();actual=run(paths[k],data);elapsed=time.perf_counter_ns()-start
                        assert actual==want,(kind,n,k)
                        if i>=5:samples[k].append(elapsed)
                result={k:stats(v) for k,v in samples.items()}
                best=min(RIVALS,key=lambda k:result[k]["median_ns"]);a=result["firin"]["median_ns"];b=result[best]["median_ns"]
                if n:
                    wins+=a<b;five+=5*a<=b
                else:
                    calibration_wins+=a<b;calibration_five+=5*a<=b
                print("STC_ARITH_SCORE",json.dumps({"sha":os.environ.get("EXPECTED"),"cpu":cpu,"kind":kind,"n":n,"best_rival":best,"ratio":b/a,"parent_ratio":result["parent"]["median_ns"]/a,"firin_ns":a,"best_ns":b,"target_ns":b/5,"runtime":result,"scope":"native process including startup and framed I/O","frozen_acceptance":False}),flush=True)
        print("STC_ARITH_SUMMARY",json.dumps({"oracle_cases":cases,"wins":wins,"fivefold":five,"total":15,"zero_iteration_wins":calibration_wins,"zero_iteration_fivefold":calibration_five,"zero_iteration_total":3,"frozen_acceptance":False}),flush=True)
if __name__=="__main__":main()
