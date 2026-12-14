"""S254 register-only polynomial arithmetic; optional ISA is not used.
Assembly is an experimental native opcode block, STC source selects the algorithm.
Test-only lowering validates all exact markers; no generalized front-end acceptance."""
import json,random,struct,subprocess,time,statistics,os,re
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob,splice
from replay_s233 import execute,M
from replay_s246_generic import words
from replay_s240 import emit_block,cpu,ORIGINAL_AFFINITY
from replay_s242 import clock_ir,call,stats,FROZEN,RIVALS
MUL=1680565633210657411
APPLY=1680565633210657412
SHORT=1680565633210657413
def lower_register(c,src,primitive=False):
 loc={}
 for line in src.decode().splitlines():
  if not line.startswith("let "):break
  loc[line[4:].split("=")[0]]=len(loc)
 st,ir=parser(c,src);assert st==0
 w=words(ir);assert w[:3]==[0,0,0] and len(w)==4+2*w[3]
 ops=list(zip(w[4::2],w[5::2]))
 edits=[]
 specs=((MUL,"product","a","b",0),(APPLY,"z","x","factor",1),(SHORT,"x","x","d",2))
 if primitive:specs=((MUL,"product","a","b",0),(APPLY,"product","a","b",1),(SHORT,"product","a","b",2))
 for mark,dst,a,b,mode in specs:
  found=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,mark),(8,loc[dst])]]
  assert len(found)==1 and sum(v==mark for _,v in ops)==1
  edits.append((found[0],[(6,loc[a]),(6,loc[b]),(1,mode),(50,0),(8,loc[dst])]))
 for i,code in sorted(edits,reverse=True):ir=splice(ir,i,i+2,code)
 return ir
def primitive_source():
 return (f"let count=input64\nlet mode=0\nlet a=0\nlet b=0\nlet product=0\nlet err=0\nwhile 0<count\nset mode=input64\nset a=input64\nset b=input64\nif mode==0\nset product={MUL}\nelse\nif mode==1\nset product={APPLY}\nelse\nif mode==2\nif b<17\nset product={SHORT}\nelse\nset err=65\nbreak\nend\nelse\nset err=65\nbreak\nend\nend\nend\nwrite64 product\nset count=count-1\nend\nexit err\n").encode()
def block_for(t,unroll):
 s=t/f"register{unroll}.S";o=t/f"register{unroll}.o";raw=t/f"register{unroll}.bin"
 s.write_text(f".set UNROLL,{unroll}\n"+(ROOT/"s254_register.S").read_text())
 subprocess.run([os.environ["CC"],"-c","-x","assembler",str(s),"-o",str(o)],check=True)
 subprocess.run(["objcopy","-O","binary","-j",".text",str(o),str(raw)],check=True)
 assert "There are no relocations" in subprocess.check_output(["readelf","-r",o],text=True)
 return raw.read_bytes()
def build(c,t,radix,unroll,timed=False):
 name=f"r{radix}u{unroll}";src=source(f"gf2_s254_register{radix}.stc")
 block=block_for(t,unroll);em=emit_block(c,t,name,block)
 ir=lower_register(c,src);st,img=run(em,ir);assert st==0 and img.count(block)==3
 path=t/(name+"-ordinary");put(path,img)
 if not timed:
  raw=lower_register(c,primitive_source(),True);st,primitive=run(em,raw);assert st==0 and primitive.count(block)==3
  pp=t/(name+"-primitive");put(pp,primitive)
  return path,pp,block
 clocksrc=source("emit_bootstrap_xorprog_shortexit_clock.stc")
 matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",clocksrc);assert len(matches)==1 and len(matches[0].splitlines())*8==1296
 clocksrc=clocksrc.replace(matches[0],b"".join(b"write64 "+str(x[0]).encode()+b"\n" for x in struct.iter_unpack("<Q",block)))
 needle=b"set size=size+1296\n";assert clocksrc.count(needle)==1
 clocksrc=clocksrc.replace(needle,f"set size=size+{len(block)}\n".encode())
 clock=t/("clock-"+name);ci=compile_stc(c,clocksrc);put(clock,ci)
 st,raw=parser(c,clocksrc);assert st==0 and run(clock,raw)==(0,ci)
 assert run(clock,ir)==(0,img)
 marked,inputs,_=clock_ir(ir);assert inputs==3
 st,body=run(clock,marked);assert st==0 and body.count(block)==3
 pp=t/(name+"-timed");put(pp,body)
 print("STC_S254_PIN",json.dumps({"name":name,"ordinary":sha(img),"body":sha(body),"opcode":sha(block),"clock_emitter":sha(ci)}),flush=True)
 return path,pp,block
def step(x):
 x^=(x<<13)&M;x^=x>>7;x^=(x<<17)&M;return x
def mul(a,b):
 z=0
 while b:
  v=b&-b;z^=a<<(v.bit_length()-1);b^=v
 while z.bit_length()>64:z^=((1<<64)|0x13ed4a358913201)<<(z.bit_length()-65)
 return z
def polynomial(x,b):
 z=0
 for k in range(64):
  if b>>k&1:z^=x
  x=step(x)
 return z
def verify(c,t,pows,oracle,radix,unroll,shard):
 path,prim,block=build(c,t,radix,unroll)
 rng=random.Random(209)
 pairs=[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)]
 records=[];expected=[]
 for a,b in pairs[shard::2]:
  records.extend(((0,a,b),(1,a,b),(2,a,b%17)))
  expected.extend((mul(a,b),polynomial(a,b),oracle(pows,b%17,a)))
 data=pack(len(records),*(v for row in records for v in row));want=pack(*expected);execute(prim,data,want)
 assert run(prim,pack(1,2,7,17))==(65,b"")
 assert run(prim,pack(1,3,7,1))==(65,b"")
 ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
 rows=[(n,0,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])]+[(rng.getrandbits(64),0,rng.getrandbits(64)) for _ in range(2048)]
 assert len(rows)==3321
 # Every power and complement plus n/i edge; generic corpus, not benchmark-only specialization.
 extra=[(n,i,rng.getrandbits(64)) for k in range(64) for n in (1<<k,M-(1<<k)) for i in (0,1,n,M)]
 extra.extend(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(1024))
 for n,i,x in (rows+extra)[shard::2]:execute(path,pack(n,i,x),pack(oracle(pows,max(0,n-i),x)))
 print("STC_S254_ACCEPT",json.dumps({"lane":"correctness","radix":radix,"unroll":unroll,"shard":shard,"cpu":cpu(),"primitive_oracle":len(records),"kernel_oracle":len((rows+extra)[shard::2]),"oracle":len(records)+len((rows+extra)[shard::2]),"negative":2,"elf_sha256":sha(path.read_bytes()),"opcode_sha256":sha(block),"optional_ISA":False,"runtime_C":False}),flush=True)
def frozen(c,t,pows,oracle):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  paths={};ordinary={}
  for radix in (3,4):
   for unroll in (1,4):
    name=f"r{radix}u{unroll}";ordinary[name],paths[name],_=build(c,t,radix,unroll,True)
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
  print("STC_S254_RIVALS",json.dumps({"cpu":cpu(),"meta":meta,"frozen_sha256":sha(frozen.read_bytes()),"c_sha256":sha(cp.read_bytes()),"rust_sha256":sha(rp.read_bytes()),"scope":"cold kernel raw clock, baseline x86-64 register-only, IO excluded"}),flush=True)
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
   print("STC_S254_SCORE",json.dumps({"cpu":cpu(),"n":str(n),"input_sha256":sha(data),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()}}),flush=True)
  print("STC_S254_ACCEPT",json.dumps({"lane":"frozen","cpu":cpu(),"oracle":60,"profiles":15,"raw":15*9*101,"runtime_C":False,"optional_ISA":False,"gate_in_body":False}),flush=True)
 finally:os.sched_setaffinity(0,orig)
def run_lane(lane,c,t,pows,oracle):
 if lane=="frozen":frozen(c,t,pows,oracle)
 else:
  _,radix,unroll,shard=lane.split("-")
  verify(c,t,pows,oracle,int(radix),int(unroll),int(shard))
