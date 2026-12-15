"""S260 opt-in native STC emitter extension.
A flagged array descriptor (16384+length) carries literal u64 words.
Opcode 51 reads the immutable, bounds-checked RX file data; ordinary
array read/write instructions may not target it. The ordinary emitter
and parser are unchanged. Test-only lowering supplies the extension.
"""
import json,random,struct,subprocess,time,statistics,os,re
from test_stc_lea_muladd import ROOT,source,put,parser,run,compile_stc,pack
from replay_s233 import execute,M
from replay_s238 import sha
from replay_s240 import cpu,ORIGINAL_AFFINITY
from replay_s242 import split,clock_ir,call,stats,FROZEN,RIVALS
from replay_s259 import candidate,batch,historical
def build(c,t,clock=False):
 name="emit_s260_const_clock.stc" if clock else "emit_s260_const.stc"
 raw=source(name);img=compile_stc(c,raw);path=t/("const-clock" if clock else "const-emitter");put(path,img)
 st,ir=parser(c,raw);assert st==0 and run(path,ir)==(0,img)
 print("STC_S260_EMITTER",json.dumps({"name":name,"sha256":sha(img),"bytes":len(img),"fixed_point":True}),flush=True)
 return path
def static_ir(ir,tables):
 prefix,base,ops=split(ir)
 assert base==0 and prefix[-1]==0 and prefix[0]==len(prefix)-2
 desc=[prefix[0]]
 for i,n in enumerate(prefix[1:-1]):
  if i in tables:
   vals=tables[i];assert 0<n<=16384 and len(vals)==n
   desc.extend([16384+n,*vals])
  else:desc.append(n)
 desc.append(0)
 rewritten=[]
 for op,arg in ops:
  assert op!=51
  if op==23:assert arg not in tables
  if op==22 and arg in tables:op=51
  rewritten.append((op,arg))
 return pack(*desc,0,len(rewritten),*(v for pair in rewritten for v in pair))
def strip_init(src):
 vals=[int(v) for _,v in re.findall(rb"^set coef\[(\d+)\]=(\d+)$",src,re.M)]
 assert vals and src.count(b"let ready=0\n")==1
 start=src.index(b"if ready==0\n");stop=src.index(b"set ready=1\nend\n",start)+len(b"set ready=1\nend\n")
 inner=src[start:stop]
 assert len(re.findall(rb"^set coef\[\d+\]=\d+$",inner,re.M))==len(vals)
 assert inner.splitlines()[0]==b"if ready==0" and inner.splitlines()[-2:]==[b"set ready=1",b"end"]
 stripped=(src[:start]+src[stop:]).replace(b"let ready=0\n",b"")
 assert not re.search(rb"^set coef\[",stripped,re.M)
 return stripped,vals
def lower(c,src,clock=False):
 s,vals=strip_init(src);st,ir=parser(c,s);assert st==0
 if clock:ir,inputs,_=clock_ir(ir);assert inputs==3
 return static_ir(ir,{0:vals}),vals
def check_elf(img,vals):
 assert img.endswith(pack(*vals))
 assert struct.unpack_from("<II",img,64)==(1,5)
 assert struct.unpack_from("<QQ",img,96)==(len(img),len(img))
def verify(c,t,pows,oracle,radix,two):
 em=build(c,t);src=candidate(radix,two);ir,vals=lower(c,batch(src))
 st,img=run(em,ir);assert st==0;check_elf(img,vals);path=t/"static";put(path,img)
 control=t/"runtime";put(control,compile_stc(c,batch(src)))
 rng=random.Random(260);rows=historical(rng)
 extra=[(n,0,rng.getrandbits(64)) for _ in range(32) for n in (0,M,17,M-33,1<<63,257,32749,M-1)]
 rows+=extra
 def want(rows):return pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows))
 def payload(rows):return pack(len(rows),*(v for row in rows for v in row))
 execute(path,payload(rows),want(rows));assert run(path,pack(0))==(0,b"")
 raw_count=0
 for case in ("small","medium","wide","mixed","repeated"):
  for count in (1,128,4096):
   sample=[]
   for j in range(count):
    n=rng.randrange(17) if case=="small" else rng.randrange(65536) if case=="medium" else rng.getrandbits(64) if case=="wide" else (rng.randrange(17) if j%2 else M-rng.randrange(1024)) if case=="mixed" else 32749
    sample.append((n,0,rng.getrandbits(64)))
   expected=want(sample);data=payload(sample);raw={"runtime":[],"static":[]}
   for j in range(7):
    order=[("runtime",control),("static",path)];rng.shuffle(order)
    for k,exe in order:
     start=time.perf_counter_ns();execute(exe,data,expected);dt=time.perf_counter_ns()-start
     if j>=2:raw[k].append(dt)
   med={k:statistics.median(v) for k,v in raw.items()};raw_count+=10
   print("STC_S260_RAW",json.dumps({"lane":"batch","radix":radix,"mul2":two,"cpu":cpu(),"case":case,"count":count,"scope":"cold process including IO","raw_ns":raw,"median_ns":med,"speedup":med["runtime"]/med["static"]}),flush=True)
 # Dedicated emitter extension negatives, not merely GF2 checksum tests.
 simple=b"array a[4]\narray b[4]\nlet i=input64\nset b[0]=7\nwrite64 a[i]^b[0]\nexit 0\n"
 st,normal=parser(c,simple);assert st==0
 data=[0,1,M,1<<63];raw=static_ir(normal,{0:data})
 assert run(c/"emitter",raw)[0]!=0
 st,elf=run(em,raw);assert st==0;check_elf(elf,data);x=t/"array-check";put(x,elf)
 for j,v in enumerate(data):execute(x,pack(j),pack(v^7))
 for j in (4,M,1<<63):
  status,out=run(x,pack(j));assert status==76 and not out
 # Ensure non-static programs remain byte-identical and no mutable alias.
 assert run(em,normal)==run(c/"emitter",normal)
 prefix,base,ops=split(normal);assert base==0
 def badops(change):
  desc=[2,16388,*data,4,0,0,len(ops)]
  return pack(*desc,*(v for pair in change(ops) for v in pair))
 rejects=[
  badops(lambda ops:[(22,a) if op==22 else (op,a) for op,a in ops]),
  badops(lambda ops:[(23,0) if op==23 else (51,a) if op==22 and a==0 else (op,a) for op,a in ops]),
  badops(lambda ops:[(51,1) if op==22 and a==0 else (op,a) for op,a in ops]),
  badops(lambda ops:[(51,16) if op==22 and a==0 else (op,a) for op,a in ops]),
  pack(1,32769),
  pack(1,0),
  pack(2,32768,*([0]*16384),16385),
 ]
 for v in rejects:
  status,out=run(em,v);assert status==65 and not out,(status,len(out))
 print("STC_S260_ACCEPT",json.dumps({"lane":"batch","cpu":cpu(),"radix":radix,"mul2":two,"oracle":len(rows)+4,"negative":len(rejects)+4,"raw":raw_count,"ordinary_bytes":control.stat().st_size,"static_bytes":path.stat().st_size,"elf_sha256":sha(img),"pure_STC_emitter":True,"frontend_extension":"test-only"}),flush=True)
def frozen(c,t,pows,oracle):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  em=build(c,t);timer=build(c,t,True);ordinary={};paths={}
  for radix in (3,4):
   for two in (0,1):
    name=f"r{radix}m{two}";src=candidate(radix,two)
    ir,vals=lower(c,src);st,img=run(em,ir);assert st==0;check_elf(img,vals)
    path=t/(name+"-ordinary");put(path,img);ordinary[name]=path
    timed,vals=lower(c,src,True);st,img2=run(timer,timed);assert st==0;check_elf(img2,vals)
    path=t/(name+"-timed");put(path,img2);paths[name]=path
    print("STC_S260_PIN",json.dumps({"name":name,"ordinary":sha(img),"body":sha(img2),"table_sha256":sha(pack(*vals)),"static_data":True}),flush=True)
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
  print("STC_S260_RIVALS",json.dumps({"cpu":cpu(),"meta":meta,"frozen_sha256":sha(frozen.read_bytes()),"c_sha256":sha(cp.read_bytes()),"rust_sha256":sha(rp.read_bytes()),"scope":"cold kernel raw clock, pure STC emitter static RX data, no runtime stores, IO excluded"}),flush=True)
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
   print("STC_S260_SCORE",json.dumps({"cpu":cpu(),"n":str(n),"input_sha256":sha(data),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()}}),flush=True)
  print("STC_S260_ACCEPT",json.dumps({"lane":"frozen","cpu":cpu(),"oracle":60,"profiles":15,"raw":15*9*101,"runtime_C":False,"optional_ISA":False,"pure_STC":True,"static_data":True,"runtime_init":False}),flush=True)
 finally:os.sched_setaffinity(0,orig)
def run_lane(lane,c,t,pows,oracle):
 if lane=="frozen":frozen(c,t,pows,oracle)
 else:
  _,radix,two=lane.split("-")
  verify(c,t,pows,oracle,int(radix),int(two))
