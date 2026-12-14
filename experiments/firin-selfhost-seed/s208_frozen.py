"""Cold code/data layout diagnostic; unchanged frozen rivals, no STC promotion."""
import hashlib,json,math,os,random,statistics,struct,subprocess,sys,tempfile,resource
from pathlib import Path
from s203_native_probe import prepare,SPECS
from s208_gen import generate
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
  with tempfile.TemporaryDirectory(prefix="s208-") as td:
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
   # Independent polynomial-basis proof for every compact coefficient.
   basis=[[1<<k for k in range(64)]]
   for _ in range(63):basis.append([oracle(pows,1,x) for x in basis[-1]])
   coefficients=0
   for w,pin in ((2,"7606b98d8b2979b7134f719cb42fbe4bb471b3ebb75da25cef764faf4b5d29bd"),(3,"d2be15e12f388a7c8db2f8e2f9292168bfe28c85e7b82e783e5cd9c8cb47d9ed"),(4,"cd842744e05f8ad84e52622434bd19835e65f03ad43a827c5f392a01fa6cdfb3")):
    data=generate(w);assert digest(data)==pin
    Path(f"compact{w}.bin").write_bytes(data)
    vals=struct.unpack("<"+"Q"*(len(data)//8),data);idx=0
    for rev in (False,True):
     for k in range((64+w-1)//w):
      for digit in range(1,1<<w):
       p=vals[idx];idx+=1;n=(digit<<(w*k))%M;n=M-n if rev else n
       for bit in range(64):
        z=0;q=p
        while q:
         v=q&-q;z^=basis[v.bit_length()-1][bit];q^=v
        assert z==oracle(pows,n,1<<bit),(w,rev,k,digit,bit)
        coefficients+=1
    assert idx==len(vals)
   specs={"w2":(2,0,0),"w2skip":(2,1,0),"w3skip":(3,1,0),"w4split":(4,1,1)}
   variants=["short",*specs];paths={};ordinary={};meta={}
   body=(ROOT/"s203_jump.S").read_text()
   a=body.index(".balign 8,0x90\ncoeff:");b=body.index("finish:",a)
   body=body[:a]+'finish:\n.pushsection .rodata,"a",@progbits\n.balign 64\n'+body[a+len(".balign 8,0x90\n"):b]+".popsection\n"
   Path("short_body.S").write_text(body.replace("cmp rdx,4","cmp rdx,16"))
   wrapper=(ROOT/"s204_clock.S").read_text()
   short=t/"short.S";short.write_text(wrapper.replace(' .incbin "selected.bin"',' #include "short_body.S"'))
   for name in variants:
    source=short if name=="short" else ROOT/"s208_clock.S"
    w,skip,split=specs.get(name,(4,0,1))
    for clk in (0,1):
     out=t/(name+("-clock" if clk else "-plain"))
     subprocess.run(["gcc","-nostdlib","-static","-no-pie",f"-Wa,--defsym,CLOCK={clk},--defsym,WIDTH={w},--defsym,SKIP={skip},--defsym,SPLIT={split},--defsym,UNROLL=1,--defsym,MASKED=1,--defsym,BITS=4,--defsym,SPARSE=1","-I",ROOT,source,"-o",out],check=True)
     elf=subprocess.check_output(["readelf","-lW",out],text=True);assert "INTERP" not in elf
     for line in elf.splitlines():
      if line.strip().startswith("LOAD"):
       parts=line.split();assert not ("W" in parts[6:-1] and "E" in parts[6:-1]),line
       if name in ("w2","w2skip","w3skip") and "E" in parts[6:-1]:
        assert int(parts[2],16)%4096+int(parts[5],16)<=4096,line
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
   r=random.Random(208)
   inputs=[(n,i,x) for n in (0,1,8,16,17,255,256,257,32749,1<<40,1<<63,M-2,M-1,M) for i in (0,1,n,M) for x in (0,1,M,r.getrandbits(64))]
   inputs.extend(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(512))
   inputs.extend((n,0,r.getrandbits(64)) for k in range(64) for n in (1<<k,M-(1<<k)))
   for n,i,x in inputs:
    data=struct.pack("<3Q",n,i,x);want=struct.pack("<Q",oracle(pows,max(0,n-i),x))
    for name in variants:execute(ordinary[name],data,want,0);execute(paths[name],data,want,1)
   for size in range(24):
    for path in [*ordinary.values(),*(paths[k] for k in variants)]:
     q=subprocess.run([path],input=b"x"*size,capture_output=True,timeout=12);assert (q.returncode,q.stdout,q.stderr)==(74,b"",b"")
   print("S208_ACCEPT",json.dumps({"oracle":len(inputs)*len(variants)*2,"invalid":24*len(variants)*2,"matrix_inverse":4096,"coefficient_checks":coefficients,"runtime_C":False,"STC_emitter":False,"source":os.environ["EXPECTED"]}),flush=True)
   cpu=next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),"unknown")
   print("S208_RIVALS",json.dumps({"cpu":cpu,"meta":meta,"c_sha256":digest(cp.read_bytes()),"rust_sha256":digest(rp.read_bytes()),"frozen_sha256":digest(GF2.read_bytes()),"clock":"raw syscall; reads/writes excluded; candidate stack operand pushes included","STC_emitter":False,"production":False}),flush=True)
   rng=random.Random(110110)
   empty_raw=[]
   for j in range(106):
    v=execute(empty_out,struct.pack("<3Q",0,0,12345),struct.pack("<Q",12345),1)
    if j>=5:empty_raw.append(v)
   print("S208_EMPTY",json.dumps(stats(empty_raw)),flush=True)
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
    print("S208_SCORE",json.dumps({"n":record["n"],"input_sha256":digest(data),"body":result,"fastest":fast,"minor_faults":{k:{"raw":v,"median":statistics.median(v)} for k,v in faults.items()},"goals":goals,"cpu":cpu,"STC_emitter":False,"production":False}),flush=True)
 finally:
  os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
