"""Cold code/data layout diagnostic; unchanged frozen rivals, no STC promotion."""
import hashlib,json,math,os,random,statistics,struct,subprocess,sys,tempfile,resource
from pathlib import Path
from s203_native_probe import prepare,SPECS
from s206_gen import generate
ROOT=Path(__file__).resolve().parent
FROZEN=ROOT.parent/"firin-native-v110"
GF2=ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json"
sys.path.insert(0,str(ROOT.parent/"firin-native-v108"))
from test_v108 import powers,oracle,apply,compose
M=(1<<64)-1
def digest(b):return hashlib.sha256(b).hexdigest()
def inv(x):
 for k in (17,34):x^=(x<<k)&M
 for k in (7,14,28,56):x^=x>>k
 for k in (13,26,52):x^=(x<<k)&M
 return x
def execute(path,data,want,clock):
 q=subprocess.run([path],input=data,capture_output=True,timeout=12)
 assert q.returncode==0 and not q.stderr and len(q.stdout)==8+8*clock and q.stdout[:8]==want,(path,q.returncode,q.stdout.hex(),want.hex())
 if clock:
  ns=struct.unpack_from("<Q",q.stdout,8)[0];assert 0<ns<10**10
  return ns
def stats(a):
 s=sorted(a);m=statistics.median(s)
 return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
def main():
 aff=os.sched_getaffinity(0);cwd=Path.cwd()
 try:
  os.sched_setaffinity(0,{min(aff)})
  with tempfile.TemporaryDirectory(prefix="s204-") as td:
   os.chdir(td);t=Path(td);prepare();pows=powers()
   back=[[inv(1<<i) for i in range(64)]]
   for _ in range(63):back.append(compose(back[-1],back[-1]))
   for a,b in zip(pows,back):
    for j in range(64):assert apply(a,b[j])==1<<j
   assert all(oracle(pows,M,1<<j)==1<<j for j in range(64))
   c="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <stdint.h>\n";rs=""
   for name,table in (("FWD",pows),("INV",back)):
    c+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
    rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
   cp=t/"gf2.c";rp=t/"gf2.rs"
   cp.write_text(c+(FROZEN/"gf2_ref.c").read_text());rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
   matrix=generate();assert len(matrix)==65536 and digest(matrix)=="60e029e83025b5a8acb32ee45f5cef149971c8b9964a3f4b04f418f97fda9821"
   Path("matrix206.bin").write_bytes(matrix)
   vals=struct.unpack("<8192Q",matrix)
   for rev in (False,True):
    for k in range(64):
     for bit in range(64):assert vals[rev*4096+k*64+bit]==oracle(pows,M-(1<<k) if rev else 1<<k,1<<bit)
   variants=["inline","split","short","matrix"];paths={};ordinary={};meta={}
   Path("selected.bin").write_bytes(Path("guard44.bin").read_bytes())
   body=(ROOT/"s203_jump.S").read_text()
   a=body.index(".balign 8,0x90\ncoeff:");b=body.index("finish:",a)
   body=body[:a]+'finish:\n.pushsection .rodata,"a",@progbits\n.balign 64\n'+body[a+len(".balign 8,0x90\n"):b]+".popsection\n"
   Path("split_body.S").write_text(body)
   Path("short_body.S").write_text(body.replace("cmp rdx,4","cmp rdx,16"))
   wrapper=(ROOT/"s204_clock.S").read_text()
   for name in variants:
    if name=="inline":src=wrapper
    else:src=wrapper.replace(' .incbin "selected.bin"',f' #include "{name}_body.S"' if name!="matrix" else ' #include "s206_matrix.S"')
    source=t/(name+".S");source.write_text(src)
    for clk in (0,1):
     out=t/(name+("-clock" if clk else "-plain"))
     subprocess.run(["gcc","-nostdlib","-static","-no-pie",f"-Wa,--defsym,CLOCK={clk},--defsym,WIDTH=4,--defsym,BITS=4,--defsym,SPARSE=1","-I",ROOT,source,"-o",out],check=True)
     elf=subprocess.check_output(["readelf","-lW",out],text=True)
     assert "INTERP" not in elf
     for line in elf.splitlines():
      if line.strip().startswith("LOAD"):assert not ("W" in line.split()[6:-1] and "E" in line.split()[6:-1]),line
     (paths if clk else ordinary)[name]=out
    meta[name]={"plain":digest(ordinary[name].read_bytes()),"clock":digest(paths[name].read_bytes()),"size":paths[name].stat().st_size}
   empty=t/"empty.S";empty.write_text(wrapper.replace(' .incbin "selected.bin"','pop rax\n add rsp,16\n push rax'))
   empty_out=t/"empty-clock"
   subprocess.run(["gcc","-nostdlib","-static","-no-pie","-Wa,--defsym,CLOCK=1",empty,"-o",empty_out],check=True)
   rivals=("gcc","clang","g++","clang++","rustc")
   for cc in rivals:
    out=t/("rival-"+cc)
    if cc=="rustc":cmd=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"-o",out]
    else:cmd=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c","-std=c++20" if "++" in cc else "-std=c17",cp,"-o",out]
    subprocess.run(cmd,check=True,capture_output=True,timeout=120);paths[cc]=out
    meta[cc]={"argv":list(map(str,cmd)),"sha256":digest(out.read_bytes()),"version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0]}
   rows=json.loads(GF2.read_text())["rows"];assert len(rows)==15
   r=random.Random(206)
   inputs=[(n,i,x) for n in (0,1,8,16,17,255,256,257,32749,1<<40,1<<63,M-2,M-1,M) for i in (0,1,n,M) for x in (0,1,M,r.getrandbits(64))]
   inputs.extend(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(512))
   for n,i,x in inputs:
    data=struct.pack("<3Q",n,i,x);want=struct.pack("<Q",oracle(pows,max(0,n-i),x))
    for name in variants:execute(ordinary[name],data,want,0);execute(paths[name],data,want,1)
   for size in range(24):
    for path in [*ordinary.values(),*(paths[k] for k in variants)]:
     q=subprocess.run([path],input=b"x"*size,capture_output=True,timeout=12);assert (q.returncode,q.stdout,q.stderr)==(74,b"",b"")
   print("S206_ACCEPT",json.dumps({"oracle":len(inputs)*len(variants)*2,"invalid":24*len(variants)*2,"matrix_inverse":4096,"matrix_entries":8192,"runtime_C":False,"STC_emitter":False,"source":os.environ["EXPECTED"]}),flush=True)
   cpu=next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),"unknown")
   print("S206_RIVALS",json.dumps({"cpu":cpu,"meta":meta,"c_sha256":digest(cp.read_bytes()),"rust_sha256":digest(rp.read_bytes()),"frozen_sha256":digest(GF2.read_bytes()),"clock":"raw syscall; reads/writes excluded; candidate stack operand pushes included","STC_emitter":False,"production":False}),flush=True)
   rng=random.Random(110110)
   empty_raw=[]
   for j in range(106):
    v=execute(empty_out,struct.pack("<3Q",0,0,12345),struct.pack("<Q",12345),1)
    if j>=5:empty_raw.append(v)
   print("S206_EMPTY",json.dumps(stats(empty_raw)),flush=True)
   for record in rows:
    data=bytes.fromhex(record["input"]);n,i,x=struct.unpack("<3Q",data);want=struct.pack("<Q",oracle(pows,max(0,n-i),x));assert want.hex()==record["checksum"]
    keys=list(paths);raw={k:[] for k in keys};faults={k:[] for k in keys}
    for j in range(106):
     order=keys[:];rng.shuffle(order)
     for k in order:
      before=resource.getrusage(resource.RUSAGE_CHILDREN).ru_minflt
      v=execute(paths[k],data,want,1)
      after=resource.getrusage(resource.RUSAGE_CHILDREN).ru_minflt
      if j>=5:raw[k].append(v);faults[k].append(after-before)
    result={k:stats(v) for k,v in raw.items()};fast=min(rivals,key=lambda k:result[k]["median_ns"])
    goals={k:{"ratio":result[fast]["median_ns"]/result[k]["median_ns"],"fivefold":5*result[k]["median_ns"]<=result[fast]["median_ns"]} for k in variants}
    print("S206_SCORE",json.dumps({"n":record["n"],"input_sha256":digest(data),"body":result,"fastest":fast,"minor_faults":{k:{"raw":v,"median":statistics.median(v)} for k,v in faults.items()},"goals":goals,"cpu":cpu,"STC_emitter":False,"production":False}),flush=True)
 finally:
  os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
