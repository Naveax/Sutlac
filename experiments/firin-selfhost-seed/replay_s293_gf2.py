"""S293 GF2 mixed radix and polynomial unroll sweep; no C or injected ASM candidate."""
import json,random,os,struct,subprocess,re
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import FROZEN,RIVALS,clock_ir,call,stats
from replay_s240 import cpu
from replay_s254 import mul
from replay_s246_generic import parse,make,passbytes
from replay_s260 import static_ir,check_elf,lower
from replay_s289 import proof_emitter
M=(1<<64)-1
POLY=0x13ed4a358913201
GEOMETRIES=tuple((r,m,a) for r in range(2,7) for m in range(1,7) for a in range(1,9))+((6,7,1),(6,7,2))
assert len(GEOMETRIES)==242 and len(set(GEOMETRIES))==242
def coefficient_table(rad):
 groups=(64+rad-1)//rad;size=1<<rad
 vals=[]
 for base in (2,(1<<63)^(POLY>>1)):
  for _ in range(groups):
   row=[1]
   for j in range(1,size):row.append(mul(row[-1],base))
   vals+=row;base=mul(row[-1],base)
 return vals
def candidate(index):
 rad,mulwidth,applywidth=GEOMETRIES[index];table=coefficient_table(rad);size=1<<rad;half=len(table)//2
 h=[f"array coef[{len(table)}]","let n=input64","let i=input64","let x=input64","let d=0","let back=0","let rev=0","let k=0","let digit=0","let p=0","let y=0","let z=0","let factor=1","let a=0","let b=0","let product=0"]
 init=[f"set coef[{i}]={v}" for i,v in enumerate(table)]
 body=["if i<n","set d=n-i","end","if x==0","set d=0","end",f"if d=={M}","set d=0","end",
 "if d<17","while 0<d","set x=x^shl64(x,13)","set x=x^shr64(x,7)","set x=x^shl64(x,17)","set d=d-1","end","end",
 "if 0<d",f"set back={M}-d","if back<d","set rev=1","set d=back","end",
 "while 0<d",f"set digit=d%{size}","if 0<digit",f"set p=coef[rev*{half}+k*{size}+digit]",
 "if factor==1","set factor=p","else","if p!=1","set a=factor","set b=p","if a<b","set y=a","set a=b","set b=y","end","set product=0","while 0<b"]
 body += ["set product=product^(a*(b%2))",f"set a=shl64(a,1)^({POLY}*shr64(a,63))","set b=shr64(b,1)"]*mulwidth
 body += ["end","set factor=product","end","end","end","set k=k+1",f"set d=shr64(d,{rad})","end",
 "if factor!=1","set p=factor","set y=x","set z=0","while 0<p"]
 body += ["set z=z^(y*(p%2))","set y=y^shl64(y,13)","set y=y^shr64(y,7)","set y=y^shl64(y,17)","set p=shr64(p,1)"]*applywidth
 body += ["end","set x=z","end","end","write64 x","exit 0"]
 return ("\n".join(h+init+body)+"\n").encode(),("\n".join(h+body)+"\n").encode(),table
def compile_pair(c,t,index):
 opt=make(c,t,"s293-gf2-static",source("rewrite_s264_interleaved_const.stc"))
 em=proof_emitter(c,t);clk=proof_emitter(c,t,True)
 src,bare,table=candidate(index)
 raw=parse(c,src);plain=parse(c,bare);ir=passbytes(opt,raw)
 assert ir==static_ir(plain,{0:table}) and ir!=raw and passbytes(opt,ir)==ir
 timed,inputs,_=clock_ir(plain);assert inputs==3
 timed=static_ir(timed,{0:table})
 original=source("gf2_s263_r4.stc");old,vals=lower(c,original);oldtimed,_=lower(c,original,True)
 ordinary={};paths={};meta={}
 for k,s,raw,marked,coeff in (("s263",original,old,oldtimed,vals),("candidate",src,ir,timed,table)):
  st,a=run(em,raw);assert st==0 and run(clk,raw)==(0,a);check_elf(a,coeff)
  st,b=run(clk,marked);assert st==0;check_elf(b,coeff)
  ordinary[k]=t/(k+"-ordinary");put(ordinary[k],a)
  paths[k]=t/(k+"-timed");put(paths[k],b)
  meta[k]={"source_blob":gitblob(s),"ir_sha256":sha(raw),"elf_sha256":sha(a),"elf_bytes":len(a),"clock_sha256":sha(b),"table_sha256":sha(pack(*coeff))}
 return ordinary,paths,meta
def frozen_rows():
 frozen=ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json"
 rows=json.loads(frozen.read_text())["rows"];assert len(rows)==15
 return [(bytes.fromhex(r["input"]),bytes.fromhex(r["checksum"])) for r in rows],sha(frozen.read_bytes())
def regression(c,t,pows,oracle,index,gate=False):
 ordinary,paths,meta=compile_pair(c,t,index)
 rng=random.Random(293800+index+(100000 if gate else 0));rows,fp=frozen_rows()
 data=[struct.unpack("<3Q",d) for d,_ in rows]
 for d in (0,1,2,7,8,15,16,17,255,256,257,32749,1<<32,1<<63,M-1,M):
  for i in (0,1,d,M):
   for x in (0,1,M,rng.getrandbits(64)):data.append((d,i,x))
 data += [tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(64)]
 checks=negative=0
 for n,i,x in data:
  payload=pack(n,i,x);want=pack(oracle(pows,max(0,n-i),x))
  for k,exe in ordinary.items():assert call(exe,payload,False)==want,(index,k,n,i,x);checks+=1
  for k,exe in paths.items():assert call(exe,payload,True)[0]==want,(index,k,n,i,x);checks+=1
 for payload in (b"",b"\x01",pack(1),pack(1,2)):
  want=run(ordinary["s263"],payload);assert want[0]!=0
  assert run(ordinary["candidate"],payload)==want;negative+=1
 print("STC_S293_GF2_REGRESSION",json.dumps({"index":index,"geometry":GEOMETRIES[index],"gate":gate,"cpu":cpu(),"oracle":checks,"negative":negative,"frozen_sha256":fp,"variants":meta}),flush=True)
def rivals(t,pows,paths):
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
 return meta
def performance(c,t,pows,oracle,index):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 ordinary,paths,meta=compile_pair(c,t,index)
 rows,fp=frozen_rows();rm=rivals(t,pows,paths)
 print("STC_S293_GF2_FAMILY",json.dumps({"index":index,"geometry":GEOMETRIES[index],"cpu":cpu(),"frozen_sha256":fp,"variants":meta,"rivals":rm,"scope":"frozen body, static data, no runtime stores"}),flush=True)
 rng=random.Random(110110);checks=raw_count=0
 for pos,(data,want) in enumerate(rows):
  n,i,x=struct.unpack("<3Q",data);assert pack(oracle(pows,max(0,n-i),x))==want
  for k,exe in ordinary.items():assert call(exe,data,False)==want;checks+=1
  for k,exe in paths.items():assert call(exe,data,True)[0]==want;checks+=1
  raw={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(index,k,pos)
    if j>=5:raw[k].append(ns)
  body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S293_GF2_SCORE",json.dumps({"index":index,"geometry":GEOMETRIES[index],"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in raw.values())
 print("STC_S293_GF2_ACCEPT",json.dumps({"index":index,"cpu":cpu(),"oracle":checks,"profiles":len(rows),"raw":raw_count,"pure_STC":True,"runtime_init":False}),flush=True)
def run_gf2(c,t,pows,oracle,index,kind):
 if kind=="gate":
  assert len({candidate(i)[0] for i in range(242)})==242
  for i in (0,47,95,143,191,241):regression(c,t,pows,oracle,i,True)
 elif kind=="regression":regression(c,t,pows,oracle,index)
 elif kind=="performance":performance(c,t,pows,oracle,index)
 else:raise ValueError(kind)
