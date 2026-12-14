"""S257 opt-in whole-kernel OP50, no optional ISA; exact original radix table pins.
STC source wrapper and self-hosted emitter, assembly implements the experimental whole kernel.
No general compiler/default admission."""
import json,random,struct,subprocess,os,re
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob,splice
from replay_s233 import execute,M
from replay_s246_generic import words
from replay_s240 import emit_block,cpu,ORIGINAL_AFFINITY
from replay_s242 import clock_ir,call,stats,FROZEN,RIVALS
from replay_s254 import mul
MARK=1680565633210657511
PINS={3:"6ed6e9fe6b4ae1f11504975c7f69d99d3481129e",4:"6ecd7b33231912c03cf08daa19ef8780d1c5d7ef"}
def table(radix):
 raw=source("gf2_s213_fuse3.stc" if radix==3 else "gf2_s213_fuse4u.stc")
 assert gitblob(raw)==PINS[radix]
 old=[int(x) for x in re.findall(rb"^set p=(\d+)$",raw,re.M)]
 groups=(64+radix-1)//radix;size=1<<radix
 result=[];coeff=[]
 for base in (2,(1<<63)^(0x13ed4a358913201>>1)):
  for k in range(groups):
   row=[1]
   for _ in range(size-1):row.append(mul(row[-1],base))
   result.extend(row);coeff.extend(row[1:]);base=mul(row[-1],base)
 assert coeff==old and len(result)==2*groups*size
 return result
def block_for(t,radix,sparse):
 name=f"red{radix}apply{sparse}";s=t/(name+".S");o=t/(name+".o");raw=t/(name+".bin")
 vals=table(4);code=(ROOT/"s257_whole.S").read_text()
 assert code.count("/* TABLE_WORDS */")==1
 code=code.replace("/* TABLE_WORDS */","\n".join(f".quad 0x{v:016x}" for v in vals))
 defs={"RADIX":4,"MASK":15,"GROUPS":16,"STRIDE":128,"SPARSE":1,"FASTSELECT":0,"MUL2":1,"RED2":radix,"APPLY2":sparse}
 s.write_text("".join(f".set {k},{v}\n" for k,v in defs.items())+code)
 subprocess.run([os.environ["CC"],"-c","-x","assembler",str(s),"-o",str(o)],check=True)
 subprocess.run(["objcopy","-O","binary","-j",".text",str(o),str(raw)],check=True)
 assert "There are no relocations" in subprocess.check_output(["readelf","-r",o],text=True)
 block=raw.read_bytes();assert len(block)%8==0 and block.count(pack(*vals))==1
 return block
def lower(c):
 src=source("gf2_s255_native.stc");st,ir=parser(c,src);assert st==0
 w=words(ir);assert w[:3]==[0,0,0] and len(w)==4+2*w[3]
 ops=list(zip(w[4::2],w[5::2]))
 hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,MARK),(8,2)]]
 assert len(hits)==1 and sum(v==MARK for _,v in ops)==1
 assert ops[:hits[0]]==[(11,0),(7,0),(11,0),(7,1),(11,0),(7,2)]
 return splice(ir,hits[0],hits[0]+2,[(6,0),(6,1),(6,2),(50,0),(8,2)])
def build(c,t,radix,sparse,timed=False):
 name=f"red{radix}apply{sparse}";block=block_for(t,radix,sparse);em=emit_block(c,t,name,block)
 ir=lower(c);st,img=run(em,ir);assert st==0 and img.count(block)==1
 path=t/(name+"-ordinary");put(path,img)
 if not timed:return path,block
 clocksrc=source("emit_bootstrap_xorprog_shortexit_clock.stc")
 matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",clocksrc);assert len(matches)==1 and len(matches[0].splitlines())*8==1296
 clocksrc=clocksrc.replace(matches[0],b"".join(b"write64 "+str(x[0]).encode()+b"\n" for x in struct.iter_unpack("<Q",block)))
 needle=b"set size=size+1296\n";assert clocksrc.count(needle)==1
 clocksrc=clocksrc.replace(needle,f"set size=size+{len(block)}\n".encode())
 clock=t/("clock-"+name);ci=compile_stc(c,clocksrc);put(clock,ci)
 st,raw=parser(c,clocksrc);assert st==0 and run(clock,raw)==(0,ci)
 assert run(clock,ir)==(0,img)
 marked,inputs,_=clock_ir(ir);assert inputs==3
 st,body=run(clock,marked);assert st==0 and body.count(block)==1
 pp=t/(name+"-timed");put(pp,body)
 print("STC_S257_PIN",json.dumps({"name":name,"ordinary":sha(img),"body":sha(body),"opcode":sha(block),"clock_emitter":sha(ci),"table_sha256":sha(pack(*table(4)))}),flush=True)
 return path,pp
def verify(c,t,pows,oracle,radix,sparse,shard):
 path,block=build(c,t,radix,sparse)
 rng=random.Random(257)
 # All single-bit and complementary exponents; multiple inputs, including zero and full live n/i range.
 rows=[(n,i,x) for k in range(64) for n in (1<<k,M-(1<<k)) for i in (0,1,n,M) for x in (0,1,M,rng.getrandbits(64))]
 rows.extend((n,0,x) for n in range(257) for x in (0,1,M,rng.getrandbits(64)))
 rows.extend(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(2048))
 rows.extend((rng.getrandbits(64),0,rng.getrandbits(64)) for _ in range(2048))
 selected=rows[shard::2]
 for n,i,x in selected:execute(path,pack(n,i,x),pack(oracle(pows,max(0,n-i),x)))
 print("STC_S257_ACCEPT",json.dumps({"lane":"correctness","red2":radix,"apply2":sparse,"shard":shard,"cpu":cpu(),"oracle":len(selected),"elf_sha256":sha(path.read_bytes()),"opcode_sha256":sha(block),"table_sha256":sha(pack(*table(4))),"optional_ISA":False,"runtime_C":False}),flush=True)
def frozen(c,t,pows,oracle):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  paths={};ordinary={}
  from replay_s256 import build as old_build
  ordinary["s256-control"],paths["s256-control"]=old_build(c,t,0,1,True)
  for radix in (0,1):
   for sparse in (0,1):
    if not (radix or sparse):continue
    name=f"red{radix}apply{sparse}";ordinary[name],paths[name]=build(c,t,radix,sparse,True)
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
  print("STC_S257_RIVALS",json.dumps({"cpu":cpu(),"meta":meta,"frozen_sha256":sha(frozen.read_bytes()),"c_sha256":sha(cp.read_bytes()),"rust_sha256":sha(rp.read_bytes()),"scope":"cold kernel raw clock, baseline x86-64 reduction and application variants, same-run control, IO excluded"}),flush=True)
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
   print("STC_S257_SCORE",json.dumps({"cpu":cpu(),"n":str(n),"input_sha256":sha(data),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()}}),flush=True)
  print("STC_S257_ACCEPT",json.dumps({"lane":"frozen","cpu":cpu(),"oracle":60,"profiles":15,"raw":15*9*101,"runtime_C":False,"optional_ISA":False,"gate_in_body":False}),flush=True)
 finally:os.sched_setaffinity(0,orig)

def native_rule(c,t,pows,oracle):
 from test_v108 import source as orig_source
 from replay_s246_generic import parse,make,passbytes
 rng=random.Random(108108)
 patterns=[];replacements=[]
 for multi in (False,True):
  orig=orig_source(multi).encode();ir=parse(c,orig);patterns.append(words(ir))
  # Replacement has no user-facing intrinsic; OP50 is generated only for the exact admitted IR.
  candidate=b"let n=input64\nlet i=input64\nlet x=input64\nset x=1680565633210657511\n"
  if multi:candidate+=b"if i<n\nset i=n\nend\n"
  candidate+=b"write64 x\n"
  if multi:candidate+=b"write64 i\n"
  candidate+=b"exit 0\n"
  raw=parse(c,candidate);w=words(raw);ops=list(zip(w[4::2],w[5::2]))
  hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,MARK),(8,2)]]
  assert len(hits)==1
  replacements.append(words(splice(raw,hits[0],hits[0]+2,[(6,0),(6,1),(6,2),(50,0),(8,2)])))
 src=source("rewrite_s257_gf2.stc")
 for name,values in zip(("p0","p1","r0","r1"),patterns+replacements):
  assert len(values)<=128
  key=("pn" if name[0]=="p" else "rn")+name[1]
  needle=f"let {key}=0\n".encode();assert src.count(needle)==1
  src=src.replace(needle,f"let {key}={len(values)}\n".encode())
  needle=f"set {name}[0]=0\n".encode();assert src.count(needle)==1
  src=src.replace(needle,"".join(f"set {name}[{i}]={v}\n" for i,v in enumerate(values)).encode())
 opt=make(c,t,"gf2-pass",src)
 # Use same-run exact S256 opcode, not the unaccepted S257 candidates.
 from replay_s256 import block_for as control_block
 block=control_block(t,0,1);em=emit_block(c,t,"rule",block)
 checks=bounded=negatives=0
 for multi in (False,True):
  old=pack(*patterns[int(multi)]);want_ir=pack(*replacements[int(multi)])
  new=passbytes(opt,old);assert new==want_ir and passbytes(opt,new)==new
  renamed=orig_source(multi).replace("let n=","let limit=").replace("let i=","let index=").replace("let x=","let state=").replace("i<n","index<limit").replace("set x=x","set state=state").replace("64(x,","64(state,").replace("set i=i+1","set index=index+1").replace("write64 x","write64 state").replace("write64 i","write64 index")
  assert parse(c,renamed)==old
  st,elf=run(em,new);assert st==0 and elf.count(block)==1
  path=t/("optimized-"+str(multi));put(path,elf)
  st,elf0=run(c/"emitter",old);assert st==0;plain=t/("plain-"+str(multi));put(plain,elf0)
  ns=[0,1,2,7,8,31,32,33,127,255,256,257,1024,1<<20,1<<40,1<<63,M-33,M-32,M-1,M]
  ns+=[rng.getrandbits(64) for _ in range(96)]
  for n in ns:
   for i in (0,1,n,M):
    for x in (0,1,M,rng.getrandbits(64)):
     want=pack(oracle(pows,max(0,n-i),x),max(n,i)) if multi else pack(oracle(pows,max(0,n-i),x))
     execute(path,pack(n,i,x),want);checks+=1
     if max(0,n-i)<=1024:execute(plain,pack(n,i,x),want);bounded+=1
  q=words(old)
  rejects=[old[:-1],old+b"x",b"x"*2049,b""]
  for j in range(len(q)):
   mutated=q[:];mutated[j]^=1;rejects.append(pack(*mutated))
  rejects.extend(parse(c,orig_source(multi).replace(a,b)) for a,b in (("13)","12)"),("7)","8)"),("17)","18)"),("i+1","i+2"),("while i<n","while n<i")))
  for raw in rejects:assert passbytes(opt,raw)==raw;negatives+=1
 print("STC_S257_RULE_ACCEPT",json.dumps({"cpu":cpu(),"rewritten_shapes":2,"oracle":checks+bounded,"native_optimized":checks,"native_bounded_control":bounded,"fallback":negatives,"native_rule_sha256":sha(opt.read_bytes()),"opcode_sha256":sha(block),"default_pipeline":"OPEN"}),flush=True)

def run_lane(lane,c,t,pows,oracle):
 if lane=="rule":native_rule(c,t,pows,oracle)
 elif lane=="frozen":frozen(c,t,pows,oracle)
 else:
  _,radix,sparse,shard=lane.split("-")
  verify(c,t,pows,oracle,int(radix),int(sparse),int(shard))
