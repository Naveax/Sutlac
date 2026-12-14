"""S251 adaptive GF2, fused floor, affinity-bound PCLMUL."""
import json,random,struct,subprocess,time,statistics,os
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob,splice
from replay_s233 import execute,M
from replay_s246_generic import words
from replay_s240 import emit_block,cpu,ORIGINAL_AFFINITY
def signed(c,t,pows,oracle,copies):
 assert gitblob((ROOT.parent/"firin-native-v118"/"test_signed_v123.py").read_bytes())=="f65f6f033239099ce08bf12c47980a911d9c7ce9"
 src=source("gf2_s251_adaptive.stc");assert src.count(b"let copies=1\n")==1
 src=src.replace(b"let copies=1\n",f"let copies={copies}\n".encode())
 img=compile_stc(c,src);path=t/"signed";put(path,img)
 rng=random.Random(123123);rows=[];expected=[];eligible=0
 for cp in (1,2,8,9):
  ns={0,1,255,256,257,32749,M,M-1,M-33,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa,0x0f0f0f0f0f0f0f0f}
  for k in range(8,64):ns.update((1<<k)+d for d in (-257,-256,-33,-1,0,1,33,255,256) if 0<=(1<<k)+d<=M)
  ns.update(rng.getrandbits(64) for _ in range(128))
  for k in range(10,56):ns.add((0xff<<k)|0x5a7)
  for n in sorted(ns):
   for i in (0,1,n,M,rng.getrandbits(64)):
    x=rng.getrandbits(64)
    if cp!=copies:continue
    d=(max(0,n-i)+(cp-1)*n)%M
    rows.append((2,n,i,x));expected.extend((oracle(pows,d,x),n if cp>1 else max(n,i)))
    if 256<d<1<<63 and d%4==3:eligible+=1
 data=pack(*(v for row in rows for v in row));want=pack(*expected)
 execute(path,pack(4,len(rows))+data,want)
 assert eligible>0
 rng=random.Random(250+copies)
 for n in (32749,0x5555555555555555,0xaaaaaaaaaaaaaaaa,M-33):
  rows2=[(2,n,0,rng.getrandbits(64)) for _ in range(4096)];data=pack(*(v for row in rows2 for v in row))
  want=pack(*(v for _,n,i,x in rows2 for v in (oracle(pows,(copies*n)%M,x),n)))
  raw={"binary":[],"signed":[],"adaptive":[]}
  for j in range(7):
   order=[("binary",2),("signed",3),("adaptive",4)];rng.shuffle(order)
   for k,mode in order:
    start=time.perf_counter_ns();execute(path,pack(mode,len(rows2))+data,want);dt=time.perf_counter_ns()-start
    if j>=2:raw[k].append(dt)
  print("STC_S251_RAW",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"n":str(n),"scope":"cold incl STC table init and IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S251_ACCEPT",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"historical_rows":len(rows),"oracle":2*len(rows),"eligible_subset":eligible,"elf_sha256":sha(img),"runtime_C":False,"scope":"adaptive exponent representation; legacy flags OPEN"}),flush=True)
def floor_ref(n,m,a,b):
 z=0
 while True:
  z+=n*(n-1)//2*(a//m)+n*(b//m);a%=m;b%=m
  y=a*n+b
  if y<m:return z&1
  n,b=divmod(y,m);m,a=a,m
def floor(c,t,shard):
 assert gitblob((ROOT.parent/"firin-native-v118"/"test_floor_mask_v128.js").read_bytes())=="b7de77cbfef5bc7ed493a263177774d8010681b6"
 state=0x31415926b8e79a01
 def rnd():
  nonlocal state
  state=(state^(state<<13))&M;state^=state>>7;state=(state^(state<<17))&M;return state
 rows=[]
 for i in range(1024):
  n,a,b=rnd(),rnd(),rnd()
  for j in range(shard,64,4):rows.append((n,j,a,b))
 for n in (0,1,2,3,1048576,1<<63,M-1,M):
  for a in (0,1,2,22,1<<63,M):
   for b in (0,1,1<<63,M):
    for j in range(shard,64,4):rows.append((n,j,a,b))
 assert len(rows)==19456
 img=compile_stc(c,source("floor_s250_mask.stc"));control=t/"floor-control";put(control,img)
 assert sha(img)=="f5243630960295564583f7c6604fcf058b5301cd0b358deb5273826e41124080"
 candidate=source("floor_s251_fused.stc");st,ir=parser(c,candidate);assert st==0
 w=words(ir);ops=list(zip(w[4::2],w[5::2]));loc={}
 for line in candidate.decode().splitlines():
  if not line.startswith("let "):break
  loc[line[4:].split("=")[0]]=len(loc)
 mark=1680565633210657313
 hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,mark),(8,loc["q"])]]
 assert len(hits)==1 and sum(v==mark for _,v in ops)==1
 ir=splice(ir,hits[0],hits[0]+2,[(6,loc[k]) for k in ("aa","nn","bb","mm")]+[(47,loc["high"]),(8,loc["q"])])
 st,img=run(c/"emitter",ir);assert st==0 and struct.pack("<Q",mark) not in img
 path=t/"floor";put(path,img)
 want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in rows))
 data=pack(*(v for row in rows for v in row))
 for mode in (0,1):execute(path,pack(mode,len(rows))+data,want)
 for data in (pack(2,0),pack(1,1,0,64,0,0)):
  assert run(path,data)==(65,b"")
 rng=random.Random(250+shard)
 for j in (shard,shard+16,shard+32,shard+60):
  cases=[(rng.getrandbits(64),j,rng.getrandbits(64),rng.getrandbits(64)) for _ in range(512)]
  data=pack(*(v for row in cases for v in row));want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in cases));raw={"software":[],"fused-generic":[],"fused-mask":[]}
  for k in range(7):
   order=[("software",1),("fused-generic",0),("fused-mask",1)];rng.shuffle(order)
   for label,mode in order:
    start=time.perf_counter_ns();execute(control if label=="software" else path,pack(mode,len(cases))+data,want);dt=time.perf_counter_ns()-start
    if k>=2:raw[label].append(dt)
  print("STC_S251_RAW",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"j":j,"scope":"cold incl IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S251_ACCEPT",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"historical_rows":len(rows),"oracle":2*len(rows),"negative":2,"elf_sha256":sha(img),"runtime_C":False,"scope":"native checked op47; first normalization mode selectable"}),flush=True)

MARK=0x251aa8912a72810
GATE=MARK+1
def lower(c,src,loc):
 st,ir=parser(c,src);assert st==0
 ops=list(zip(words(ir)[4::2],words(ir)[5::2]));edits=[]
 for marker,target,repl in ((MARK,"product",[(6,loc["a"]),(6,loc["b"]),(6,loc["gate"]),(50,0),(8,loc["product"])]),(GATE,"gate",[(1,0),(1,0),(1,2),(50,0),(8,loc["gate"])])):
  hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,marker),(8,loc[target])]]
  assert len(hits)==1 and sum(v==marker for _,v in ops)==1
  edits.append((hits[0],repl))
 for i,repl in sorted(edits,reverse=True):ir=splice(ir,i,i+2,repl)
 return ir
def pclmul(c,t,pows,oracle):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  src=source("gf2_s213_fuse3.stc");assert gitblob(src)=="6ed6e9fe6b4ae1f11504975c7f69d99d3481129e"
  a=src.index(b"set a=factor\nset b=p\nset product=0\n");b=src.index(b"set factor=product\n",a)
  src=src[:a]+("set a=factor\nset b=p\nset product="+str(MARK)+"\n").encode()+src[b:]
  src=src.replace(b"let product=0\n",b"let product=0\nlet gate=0\n"+("set gate="+str(GATE)+"\n").encode())
  loc={}
  for line in src.decode().splitlines():
   if not line.startswith("let "):break
   loc[line[4:].split("=")[0]]=len(loc)
  ir=lower(c,src,loc)
  primitive=("let mode=input64\nlet count=input64\nlet a=0\nlet b=0\nlet product=0\nlet gate=0\nif mode==1\nset gate="+str(GATE)+"\nend\nwrite64 gate\nwhile 0<count\nset a=input64\nset b=input64\nset product="+str(MARK)+"\nwrite64 product\nset count=count-1\nend\nexit 0\n").encode()
  pir=lower(c,primitive,{"a":2,"b":3,"product":4,"gate":5})
  paths={};prims={}
  for name,per in (("per-call",1),("cached",0)):
   s=t/(name+".S");o=t/(name+".o");raw=t/(name+".bin")
   s.write_text(f".set PER_CALL,{per}\n"+(ROOT/"s251_mul_cached.S").read_text())
   subprocess.run([os.environ["CC"],"-c","-x","assembler",str(s),"-o",str(o)],check=True)
   subprocess.run(["objcopy","-O","binary","-j",".text",str(o),str(raw)],check=True)
   assert "There are no relocations" in subprocess.check_output(["readelf","-r",o],text=True)
   block=raw.read_bytes();em=emit_block(c,t,name,block)
   for kind,code,where in (("kernel",ir,paths),("primitive",pir,prims)):
    st,img=run(em,code);assert st==0 and img.count(block)==2
    path=t/(name+"-"+kind);put(path,img);where[name]=path
    print("STC_S251_PIN",json.dumps({"name":name,"kind":kind,"elf_sha256":sha(img),"opcode_sha256":sha(block),"fixed_point":True}),flush=True)
  rng=random.Random(209);pairs=[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)]
  def mul(a,b):
   z=0
   while b:
    v=b&-b;z^=a<<(v.bit_length()-1);b^=v
   while z.bit_length()>64:z^=((1<<64)|0x13ed4a358913201)<<(z.bit_length()-65)
   return z
  data=pack(len(pairs),*(v for row in pairs for v in row));want=pack(*(mul(a,b) for a,b in pairs))
  flags=next((l.split(":",1)[1].split() for l in open("/proc/cpuinfo") if l.startswith("flags")),[]);gates={}
  for name,path in prims.items():
   execute(path,pack(0)+data,pack(0)+want)
   q=subprocess.run([path],input=pack(1)+data,capture_output=True,timeout=30)
   assert q.returncode==0 and not q.stderr and q.stdout[8:]==want
   g=struct.unpack_from("<Q",q.stdout)[0];assert g in (0,1)
   if g:assert "pclmulqdq" in flags
   gates[name]=g
  assert len(set(gates.values()))==1
  multi=0
  if len(ORIGINAL_AFFINITY)>1:
   os.sched_setaffinity(0,set(sorted(ORIGINAL_AFFINITY)[:2]))
   try:execute(prims["cached"],pack(1)+data,pack(0)+want);multi=len(pairs)
   finally:os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
  ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  rows=[(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
  assert len(rows)==3321
  for n,x in rows:execute(paths["cached"],pack(n,0,x),pack(oracle(pows,n,x)))
  print("STC_S251_ACCEPT",json.dumps({"lane":"pclmul","cpu":cpu(),"gate":gates["cached"],"primitive_oracle":4*len(pairs),"multi_affinity_oracle":multi,"historical_rows":len(rows),"oracle":4*len(pairs)+multi+len(rows),"runtime_C":False,"dynamic_affinity":"OPEN"}),flush=True)
  raw={k:[] for k in prims}
  for j in range(13):
   order=list(prims);rng.shuffle(order)
   for k in order:
    start=time.perf_counter_ns();execute(prims[k],pack(1)+data,pack(gates[k])+want);dt=time.perf_counter_ns()-start
    if j>=2:raw[k].append(dt)
  print("STC_S251_RAW",json.dumps({"lane":"pclmul","cpu":cpu(),"gate":gates["cached"],"count":len(pairs),"scope":"cold batch including IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 finally:os.sched_setaffinity(0,orig)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pclmul":pclmul(c,t,pows,oracle)
 elif lane.startswith("signed-"):signed(c,t,pows,oracle,int(lane.split("-")[1]))
 else:floor(c,t,int(lane.split("-")[1]))
