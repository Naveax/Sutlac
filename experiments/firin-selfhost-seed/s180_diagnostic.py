"""S180 diagnostic: exact historical S171 opcode and unchanged V110 reference
kernels at the SAME shared-library call boundary. Not a frozen result.
No baseline subtraction, no input filtering beyond predeclared final timing
positions, no algorithm substitution in the rivals.
"""
from pathlib import Path
import hashlib,os,re,subprocess,sys,tempfile,random,struct,json,statistics,math
ROOT=Path(__file__).resolve().parent
REF=ROOT.parent/"firin-native-v110"
sys.path.insert(0,str(REF))
from fixtures import NAMES,words_for,sizes
FAMILIES=("large22","largegold","largeneg","scheduled","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2")
KEYS=("noop","stc","gcc","clang","g++","clang++","rustc")
MASK=2**64-1
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def floor(n,m,a,b):
    s=0
    while True:
        q,a=divmod(a,m);s+=n*(n-1)//2*q
        q,b=divmod(b,m);s+=n*q
        y=a*n+b
        if y<m:return s
        n,b=divmod(y,m);m,a=a,m
def oracle(w):
    n,a,b,c,d=w[:5];x=(a*b+c*d)&MASK;stride=(b+d)&MASK
    return sum((floor(n,1<<k,stride,x)&1)<<k for k in range(64))
def stats(v):
    a=sorted(v);m=statistics.median(a)
    return {"median_ns":m,"p95_ns":a[math.ceil(len(a)*.95)-1],"p99_ns":a[math.ceil(len(a)*.99)-1],"mad_ns":statistics.median(abs(x-m) for x in a)}
def run():
    family=sys.argv[1];assert family in FAMILIES
    idx=NAMES.index(family);cc=os.environ["CC"];assert cc in ("gcc","clang")
    affinity=os.sched_getaffinity(0)
    os.sched_setaffinity(0,{min(affinity)})
    cwd=Path.cwd()
    try:
        with tempfile.TemporaryDirectory(prefix="s180-") as td:
            os.chdir(td);t=Path(td)
            data=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
            match=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",data);assert len(match)==1
            base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in match[0].splitlines())
            assert len(base)==1296 and hashlib.sha256(base).hexdigest()=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
            Path("base.bin").write_bytes(base)
            csrc=REF/"reference.c";rsrc=REF/"reference.rs"
            # Compile the existing source verbatim through inclusion. Only the
            # program entry point is renamed; kernel and arithmetic stay intact.
            Path("adapter.c").write_text('#define main frozen_entry\n#include "'+str(csrc)+'"\n#undef main\n#ifdef __cplusplus\nextern "C"\n#endif\nU bench_kernel(U n,U a,U b,U c,U d,U e,U f,U g){return kernel(n,a,b,c,d,e,f,g);}\n')
            Path("adapter.rs").write_bytes(rsrc.read_bytes()+b'\n#[no_mangle]\npub extern "C" fn bench_kernel(n:u64,a:u64,b:u64,c:u64,d:u64,e:u64,f:u64,g:u64)->u64 {kernel(env!("CASE").parse().unwrap(),n,a,b,c,d,e,f,g)}\n')
            env=dict(os.environ,CASE=str(idx));cmds={}
            cmds["stc"]=[cc,"-shared","-fPIC",str(ROOT/"s180_stc.S"),"-o","stc.so"]
            for k in KEYS[2:-1]:
                cmds[k]=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17","-shared","-fPIC",f"-DCASE={idx}","-DORDINARY","adapter.c","-o",k+".so"]
            cmds["rustc"]=["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=native","--cfg","ordinary","--crate-type","cdylib","adapter.rs","-o","rustc.so"]
            for k,cmd in cmds.items():subprocess.run(cmd,env=env,check=True,timeout=120)
            print("S180_PROVENANCE",json.dumps({"family":family,"source":os.environ["EXPECTED"],"reference_c":digest(csrc),"reference_rs":digest(rsrc),"fixtures":digest(REF/"fixtures.py"),"opcode":digest("base.bin"),"commands":cmds,"libraries":{k:digest(k+".so") for k in cmds},"versions":{k:subprocess.check_output([k,"--version"],text=True).splitlines()[0] for k in KEYS[2:]}}),flush=True)
            rng=random.Random(35035+idx);tr,ho,fin=sizes(family)
            prior=[words_for(family,n,rng) for n in (*tr,*ho)]
            rows=[words_for(family,n,rng) for n in fin]
            assert len(rows)==6 and all(len(w)==5 for w in rows)
            with open("input.bin","wb") as f:
                f.write(struct.pack("<Q",len(rows)))
                for w in rows:f.write(struct.pack("<9Q",*w,0,0,0,oracle(w)))
            print("S180_INPUT",json.dumps({"rows":rows,"sha256":digest("input.bin"),"positions":[3,4,5],"diagnostic_only":True}),flush=True)
            subprocess.run([cc,"-std=c17","-O3","-Wall","-Wextra","-Werror",str(ROOT/"s180_batch.c"),"-ldl","-o","batch"],check=True)
            q=subprocess.run([str(t/"batch"),"input.bin",family,*["./"+k+".so" for k in KEYS[1:]]],capture_output=True,text=True,check=True,timeout=180)
            print(q.stdout,end="",flush=True)
            seen={};data={}
            for line in q.stdout.splitlines():
                if not line.startswith("RAW "):continue
                row,mode,batch,j,i,elapsed=map(int,line.split()[1:])
                assert row in (3,4,5) and mode in (0,1) and batch in (1,64,512) and 0<=j<17 and 0<=i<len(KEYS) and elapsed>0
                key=(row,mode,batch,j,i);assert key not in seen;seen[key]=1
                data.setdefault((row,mode,batch,i),[]).append(elapsed/batch)
            assert len(seen)==3*2*3*17*7 and q.stdout.rstrip().endswith("ACCEPT 6 6")
            for row in (3,4,5):
                for mode in (0,1):
                    for batch in (1,64,512):
                        v={k:stats(data[row,mode,batch,i]) for i,k in enumerate(KEYS)}
                        best=min(KEYS[2:],key=lambda k:v[k]["median_ns"])
                        print("S180_DIAGNOSTIC",json.dumps({"family":family,"n":rows[row][0],"clock":"syscall" if mode==0 else "libc","batch":batch,"stats":v,"fastest":best,"ratio":v[best]["median_ns"]/v["stc"]["median_ns"],"frozen":False}),flush=True)
            print("S180_ACCEPT",json.dumps({"oracle":36,"raw":len(seen),"diagnostic":True,"production":False}),flush=True)
    finally:
        os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=="__main__":run()
