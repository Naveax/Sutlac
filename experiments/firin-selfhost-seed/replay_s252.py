"""New S252 candidates; independent frozen rival benchmark, not default promotion."""
import json,random,struct,subprocess,time,statistics,os,re
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob,splice
from replay_s233 import execute,M
from replay_s246_generic import words
from replay_s240 import emit_block,cpu,ORIGINAL_AFFINITY
from replay_s251 import lower,MARK,GATE
from replay_s242 import clock_ir,call,stats,FROZEN,RIVALS
def signed(c,t,pows,oracle,copies):
 assert gitblob((ROOT.parent/"firin-native-v118"/"test_signed_v123.py").read_bytes())=="f65f6f033239099ce08bf12c47980a911d9c7ce9"
 src=source("gf2_s252_fastselect.stc");assert src.count(b"let copies=1\n")==1
 src=src.replace(b"let copies=1\n",f"let copies={copies}\n".encode())
 img=compile_stc(c,src);path=t/"signed";put(path,img)
 control=t/"adaptive-control";put(control,compile_stc(c,source("gf2_s251_adaptive.stc").replace(b"let copies=1\n",f"let copies={copies}\n".encode())))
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
  raw={"adaptive-old":[],"signed":[],"adaptive-new":[]}
  for j in range(7):
   order=[("adaptive-old",4),("signed",3),("adaptive-new",4)];rng.shuffle(order)
   for k,mode in order:
    start=time.perf_counter_ns();execute(control if k=="adaptive-old" else path,pack(mode,len(rows2))+data,want);dt=time.perf_counter_ns()-start
    if j>=2:raw[k].append(dt)
  print("STC_S252_RAW",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"n":str(n),"scope":"cold incl STC table init and IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S252_ACCEPT",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"historical_rows":len(rows),"oracle":2*len(rows),"eligible_subset":eligible,"elf_sha256":sha(img),"runtime_C":False,"scope":"adaptive exponent representation; legacy flags OPEN"}),flush=True)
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
 def lower_floor(name,extended):
  candidate=source(name);st,ir=parser(c,candidate);assert st==0
  ops=list(zip(words(ir)[4::2],words(ir)[5::2]));loc={}
  for line in candidate.decode().splitlines():
   if not line.startswith("let "):break
   loc[line[4:].split("=")[0]]=len(loc)
  mark=1680565633210657313
  repl={mark:[(6,loc[k]) for k in ("aa","nn","bb","mm")]+[(47,loc["high"]),(8,loc["q"])]}
  if extended:
   for j,v in enumerate(("aa","bb"),1):repl[mark+j]=[(1,0),(6,loc[v]),(6,loc["mm"]),(48,loc["rem"]),(8,loc["q"])]
  edits=[]
  for m,code in repl.items():
   hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,m),(8,loc["q"])]]
   assert len(hits)==1 and sum(v==m for _,v in ops)==1
   edits.append((hits[0],code))
  for i,code in sorted(edits,reverse=True):ir=splice(ir,i,i+2,code)
  st,img=run(c/"emitter",ir);assert st==0 and all(struct.pack("<Q",m) not in img for m in repl)
  return img
 control=t/"floor-control";img=lower_floor("floor_s251_fused.stc",False);assert sha(img)=="a1315df194456bd32a5dda6a4e7d2f32ebf3075e2964064851a9e10ec3195c33";put(control,img)
 img=lower_floor("floor_s252_divrem.stc",True);path=t/"floor";put(path,img)
 want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in rows))
 data=pack(*(v for row in rows for v in row))
 for mode in (0,1):execute(path,pack(mode,len(rows))+data,want)
 for data in (pack(2,0),pack(1,1,0,64,0,0)):
  assert run(path,data)==(65,b"")
 rng=random.Random(250+shard)
 for j in (shard,shard+16,shard+32,shard+60):
  cases=[(rng.getrandbits(64),j,rng.getrandbits(64),rng.getrandbits(64)) for _ in range(512)]
  data=pack(*(v for row in cases for v in row));want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in cases));raw={"fused-old":[],"divrem-generic":[],"divrem-mask":[]}
  for k in range(7):
   order=[("fused-old",1),("divrem-generic",0),("divrem-mask",1)];rng.shuffle(order)
   for label,mode in order:
    start=time.perf_counter_ns();execute(control if label=="fused-old" else path,pack(mode,len(cases))+data,want);dt=time.perf_counter_ns()-start
    if k>=2:raw[label].append(dt)
  print("STC_S252_RAW",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"j":j,"scope":"cold incl IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S252_ACCEPT",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"historical_rows":len(rows),"oracle":2*len(rows),"negative":2,"elf_sha256":sha(img),"runtime_C":False,"scope":"native checked op47+op48; first normalization mode selectable"}),flush=True)
def frozen(c,t,pows,oracle):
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
  paths={};ordinary={}
  for name,per in (("per-call",1),("cached",0)):
   s=t/(name+".S");o=t/(name+".o");raw=t/(name+".bin")
   s.write_text(f".set PER_CALL,{per}\n"+(ROOT/"s251_mul_cached.S").read_text())
   subprocess.run([os.environ["CC"],"-c","-x","assembler",str(s),"-o",str(o)],check=True)
   subprocess.run(["objcopy","-O","binary","-j",".text",str(o),str(raw)],check=True)
   assert "There are no relocations" in subprocess.check_output(["readelf","-r",o],text=True)
   block=raw.read_bytes();em=emit_block(c,t,name,block)
   st,img=run(em,ir);assert st==0 and img.count(block)==2
   path=t/(name+"-ordinary");put(path,img);ordinary[name]=path
   clocksrc=source("emit_bootstrap_xorprog_shortexit_clock.stc")
   matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",clocksrc);assert len(matches)==1 and len(matches[0].splitlines())*8==1296
   clocksrc=clocksrc.replace(matches[0],b"".join(b"write64 "+str(x[0]).encode()+b"\n" for x in struct.iter_unpack("<Q",block)))
   needle=b"set size=size+1296\n";assert clocksrc.count(needle)==1
   clocksrc=clocksrc.replace(needle,f"set size=size+{len(block)}\n".encode())
   clock=t/("clock-"+name);ci=compile_stc(c,clocksrc);put(clock,ci)
   st,rawir=parser(c,clocksrc);assert st==0 and run(clock,rawir)==(0,ci)
   assert run(clock,ir)==(0,img)
   timed,inputs,_=clock_ir(ir);assert inputs==3
   st,body=run(clock,timed);assert st==0 and body.count(block)==2
   path=t/(name+"-timed");put(path,body);paths[name]=path
   print("STC_S252_PIN",json.dumps({"name":name,"ordinary":sha(img),"body":sha(body),"opcode":sha(block),"clock_emitter":sha(ci)}),flush=True)
  from test_v108 import apply,compose
  def inv(x):
   for k in (17,34):x^=(x<<k)&M
   for k in (7,14,28,56):x^=x>>k
   for k in (13,26,52):x^=(x<<k)&M
   return x
  back=[[inv(1<<i) for i in range(64)]]
  for _ in range(63):back.append(compose(back[-1],back[-1]))
  for a,b in zip(pows,back):
   for j in range(64):assert apply(a,b[j])==1<<j
  cc="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <stdint.h>\n";rs=""
  for name,table in (("FWD",pows),("INV",back)):
   cc+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
   rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
  cp=t/"gf2.c";rp=t/"gf2.rs";cp.write_text(cc+(FROZEN/"gf2_ref.c").read_text());rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
  meta={}
  for k in RIVALS:
   exe=t/("rival-"+k)
   if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"-o",exe]
   else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",cp,"-o",exe]
   subprocess.run(cmd,check=True,capture_output=True,timeout=120);paths[k]=exe
   meta[k]={"argv":list(map(str,cmd)),"sha256":sha(exe.read_bytes()),"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
  frozen=ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json";rows=json.loads(frozen.read_text())["rows"];assert len(rows)==15
  print("STC_S252_RIVALS",json.dumps({"cpu":cpu(),"meta":meta,"frozen_sha256":sha(frozen.read_bytes()),"c_sha256":sha(cp.read_bytes()),"rust_sha256":sha(rp.read_bytes()),"scope":"cold kernel raw clock, gate inside measured body; IO excluded"}),flush=True)
  rng=random.Random(110110)
  for row in rows:
   data=bytes.fromhex(row["input"]);n,i,x=struct.unpack("<3Q",data);want=pack(oracle(pows,max(0,n-i),x));assert want.hex()==row["checksum"]
   for path in ordinary.values():assert call(path,data,False)==want
   raw={k:[] for k in paths}
   for j in range(106):
    order=list(paths);rng.shuffle(order)
    for k in order:
     got,ns=call(paths[k],data,True);assert got==want
     if j>=5:raw[k].append(ns)
   body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
   scores={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
   print("STC_S252_SCORE",json.dumps({"cpu":cpu(),"n":str(n),"input_sha256":sha(data),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()}}),flush=True)
  print("STC_S252_ACCEPT",json.dumps({"lane":"pclmul","cpu":cpu(),"oracle":30,"profiles":15,"raw":15*7*101,"runtime_C":False,"dynamic_affinity":"OPEN","gate_in_body":True}),flush=True)
 finally:os.sched_setaffinity(0,orig)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pclmul":frozen(c,t,pows,oracle)
 elif lane.startswith("signed-"):signed(c,t,pows,oracle,int(lane.split("-")[1]))
 else:floor(c,t,int(lane.split("-")[1]))
