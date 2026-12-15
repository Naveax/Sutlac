"""S269 generic straight-line IR algebra, independently generated native semantics.
Restricted validated grammar only; unsupported or malformed IR unchanged."""
import json,os,random,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
from replay_s246_generic import parse,make,passbytes,words
from replay_s245 import oracle
M=(1<<64)-1
FROZEN_NAMES=["identity_factor","identity_square","identity_cross","ssa_dag_8","ssa_dag_32"]
def emit(c,t,name,ir):
 st,img=run(c/"emitter",ir);assert st==0,(name,st)
 p=t/name;put(p,img);return p,img
def generated(c,t,lane,p,prior):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 category=shard//5;rng=random.Random(269000+shard)
 checks=negative=changed=old_changed=before=after=old_bytes=0
 for k in range(24):
  u=rng.getrandbits(64);v=rng.getrandbits(64)
  if category==0:
   expr=["(0+a)+(b*1)","(a*0)+(0*b)","(0^a)+(1*b)","(a^a)+(b-b)"][k%4]
   model=[lambda a,b:(a+b)&M,lambda a,b:0,lambda a,b:(a+b)&M,lambda a,b:0][k%4]
  elif category==1:
   expr=[f"((a+{u})-{v})",f"((a-{u})+{v})",f"((a-{u})-{v})",f"((a+{u})+{v})"][k%4]
   model=[lambda a,b:(a+u-v)&M,lambda a,b:(a-u+v)&M,lambda a,b:(a-u-v)&M,lambda a,b:(a+u+v)&M][k%4]
  elif category==2:
   expr=[f"((a^{u})^{u})",f"((a^{u})^{v})",f"((a*{u})*{v})",f"(((a+b)*{u})*{v})"][k%4]
   model=[lambda a,b:a,lambda a,b:a^u^v,lambda a,b:a*u*v&M,lambda a,b:(a+b)*u*v&M][k%4]
  else:
   expr=[f"(((a+b)+{u})-{u})",f"((a+b)^{v})^{v}",f"((a*{u})+{v})-{v}",f"((a^b)+{u})+{v}"][k%4]
   model=[lambda a,b:(a+b)&M,lambda a,b:(a+b)&M,lambda a,b:a*u&M,lambda a,b:((a^b)+u+v)&M][k%4]
  src=f"let a=input64\nlet b=input64\nlet t=0\nset t={expr}\nwrite64 t\nexit 0\n"
  ir=parse(c,src);old=passbytes(prior,ir);new=passbytes(p,ir)
  assert len(new)<=len(old)<=len(ir),(category,k)
  assert new!=ir,(category,k,expr)
  changed+=new!=ir;old_changed+=old!=ir
  a,img=emit(c,t,"base",ir);b,oldimg=emit(c,t,"old",old);d,newimg=emit(c,t,"new",new)
  before+=len(img);after+=len(newimg);old_bytes+=len(oldimg)
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(27)]]:
   data=pack(x,y);want=pack(model(x,y))
   for z in (a,b,d):assert call(z,data,False)==want,(category,k,expr,x,y);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(d,data);negative+=1
 # Explicit ordered writes and consumption, including reads later assigned.
 ir=parse(c,"let a=input64\nlet b=input64\nlet x=0\nset x=a*0\nwrite64 x\nset a=input64\nwrite64 a\nwrite64 b-b\nexit 0\n")
 new=passbytes(p,ir);assert new!=ir
 a,_=emit(c,t,"ordered-base",ir);b,_=emit(c,t,"ordered-new",new)
 for data in (b"",pack(1),pack(1,2),pack(1,2,3),pack(M,0,M)):
  assert run(a,data)==run(b,data);checks+=1
 rejects=[parse(c,x) for x in ("let x=input64\nwrite64 x%0\nexit 0\n","array a[16]\nlet n=input64\nwrite64 a[n]\nexit 0\n","let n=input64\nwhile 0<n\nset n=n-1\nend\nwrite64 n\nexit 0\n","fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 rejects += [b"",ir[:-1],ir+b"x",b"x"*16385,pack(0,0,0,1,2,0),pack(0,0,0,2,6,M,10,0)]
 for v in rejects:assert passbytes(p,v)==v;negative+=1
 print("STC_S269_GENERIC_ACCEPT",json.dumps({"shard":shard,"category":category,"cpu":cpu(),"oracle":checks,"negative":negative,"programs":changed,"old_changed":old_changed,"elf_bytes_original":before,"elf_bytes_s246":old_bytes,"elf_bytes_s269":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p,prior):
 assert lane in FROZEN_NAMES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 original=fixture(lane).encode();ir=parse(c,original)
 irs={"original":ir,"s246":passbytes(prior,ir),"s269":passbytes(p,ir)}
 assert len(irs["s269"])<=len(irs["s246"])<=len(ir)
 ordinary={};paths={};meta={}
 for k,raw in irs.items():
  a,img=emit(c,t,k+"-ordinary",raw);assert run(timer,raw)==(0,img);ordinary[k]=a
  marked,ninputs,_=clock_ir(raw);st,b=run(timer,marked);assert st==0
  paths[k]=t/(k+"-timed");put(paths[k],b)
  meta[k]={"ir_sha256":sha(raw),"ir_bytes":len(raw),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b)}
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 first=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 corpus=first+final+[words_for(lane,n,rng) for n in (0,1,M,1<<63,*[rng.getrandbits(64) for _ in range(64)])]
 checks=0
 for w in corpus:
  assert len(w)==ninputs;data=pack(*w);want=pack(oracle(lane,w))
  for k in ordinary:
   assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(lane,k,w);checks+=2
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size}
 for w in final:
  data=pack(*w);want=pack(oracle(lane,w))
  for k,path in paths.items():assert call(path,data,True)[0]==want;checks+=1
 print("STC_S269_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_blob":gitblob(original),"rule_sha256":sha(p.read_bytes()),"variants":meta,"changed":irs["s269"]!=ir,"incremental_change":irs["s269"]!=irs["s246"]}),flush=True)
 raw_count=0
 for pos in (4,3,5):
  w=final[pos];data=pack(*w);want=pack(oracle(lane,w));samples={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(lane,k,pos)
    if j>=5:samples[k].append(ns)
  body={k:stats(v) for k,v in samples.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S269_SCORE",json.dumps({"family":lane,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S269_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"profiles":3,"raw":raw_count,"changed":irs["s269"]!=ir,"incremental_change":irs["s269"]!=irs["s246"],"pure_STC":True,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 src=source("rewrite_s269_algebra.stc")
 stack=[]
 for line in src.decode().splitlines():
  if line.startswith(("if ","while ","fn ")):stack.append(line.split()[0])
  elif line=="else":assert stack and stack[-1]=="if"
  elif line=="end":assert stack;stack.pop()
 assert not stack
 p=make(c,t,"algebra-pass",src)
 prior=make(c,t,"s246-pass",source("rewrite_s246_straight.stc"))
 if lane.startswith("generic-"):generated(c,t,lane,p,prior)
 else:frozen(c,t,lane,p,prior)
