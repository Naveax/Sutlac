"""S270 native value numbering and dead pure-store elimination.
Restricted straight-line u64 grammar; no CFG or general allocator claims."""
import json,random,os,subprocess
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes
from replay_s242 import FROZEN,call,NAMES,fixture,words_for,sizes,clock_ir,stats,RIVALS
from replay_s245 import oracle
from replay_s240 import cpu
import replay_s269 as prev
M=(1<<64)-1
FROZEN_NAMES=["identity_factor","identity_square","identity_cross","ssa_dag_1","ssa_dag_8","ssa_dag_32"]
def generated(c,t,lane,p,prior):
 shard=int(lane.split("-")[1]);assert 0<=shard<19
 rng=random.Random(270000+shard);checks=negative=changed=before=after=0
 category=shard%5
 for k in range(20):
  u,v=rng.getrandbits(64),rng.getrandbits(64)
  base="let a=input64\nlet b=input64\nlet x=0\nlet y=0\nlet z=0\n"
  if category==0:
   body=f"set x=(a+b)*{u}\nset y=(b+a)*{u}\nset z=x^y\n";model=lambda a,b:0
  elif category==1:
   body=f"set x=a^((b+{u})*{v})\nset x=x^((b+{u})*{v})\nset z=x\n";model=lambda a,b:a
  elif category==2:
   body=f"set x=a*b\nset y=x\nset a=a+{u}\nset z=y^(a*b)\n";model=lambda a,b:((a*b)&M)^(((a+u)*b)&M)
  elif category==3:
   body=f"set x=(a+b)*{u}\nset x=(a-b)*{v}\nset z=x\n";model=lambda a,b:(a-b)*v&M
  else:
   body=f"set x=(a+b)*{u}\nset y=x\nset x=a^{v}\nset z=(y^x)^x\n";model=lambda a,b:(a+b)*u&M
  ir=parse(c,base+body+"write64 z\nexit 0\n")
  old=passbytes(prior,ir);new=passbytes(p,old)
  assert len(new)<len(old),(category,k,len(old),len(new))
  changed+=1;before+=len(old);after+=len(new)
  a,_=prev.emit(c,t,"base",ir);b,_=prev.emit(c,t,"prior",old);d,_=prev.emit(c,t,"new",new)
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(27)]]:
   data=pack(x,y);want=pack(model(x,y))
   for z in (a,b,d):assert call(z,data,False)==want,(category,k,x,y);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(d,data);negative+=1
 # Direct input in an expression cannot be erased; an overwritten input assignment
 # still consumes input; output and exit ordering are observable.
 cases=["let a=input64\nlet b=0\nset b=input64*0\nset b=7\nwrite64 b\nwrite64 input64\nexit 0\n","let a=input64\nlet b=0\nset b=a+1\nwrite64 b\nset b=a+2\nwrite64 b\nexit 0\n","let a=input64\nlet b=0\nset b=input64\nset b=a\nwrite64 b\nwrite64 input64\nexit 0\n","let a=input64\nlet b=0\nset b=a+1\nset a=b\nset b=9\nwrite64 a\nexit 0\n"]
 for src in cases:
  ir=parse(c,src);new=passbytes(p,ir)
  a,_=prev.emit(c,t,"effect-base",ir);b,_=prev.emit(c,t,"effect-new",new)
  for data in (b"",pack(1),pack(1,2),pack(1,2,3),pack(M,0,M)):
   assert run(a,data)==run(b,data);checks+=1
 rejects=[parse(c,x) for x in ("let x=input64\nwrite64 x%0\nexit 0\n","array a[16]\nlet n=input64\nwrite64 a[n]\nexit 0\n","let n=input64\nwhile 0<n\nset n=n-1\nend\nwrite64 n\nexit 0\n","fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 rejects += [b"",ir[:-1],ir+b"x",b"x"*16385,pack(0,0,0,1,2,0),pack(0,0,0,2,6,M,10,0)]
 for v in rejects:assert passbytes(p,v)==v;negative+=1
 print("STC_S270_GENERIC_ACCEPT",json.dumps({"shard":shard,"category":category,"cpu":cpu(),"oracle":checks,"negative":negative,"programs":changed,"ir_bytes_prior":before,"ir_bytes_new":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p,prior):
 assert lane in FROZEN_NAMES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 original=fixture(lane).encode();ir=parse(c,original)
 base=passbytes(prior,ir)
 irs={"original":ir,"s269":base,"s270":passbytes(p,base)}
 assert len(irs["s270"])<=len(irs["s269"])<=len(ir)
 ordinary={};paths={};meta={}
 for k,raw in irs.items():
  a,img=prev.emit(c,t,k+"-ordinary",raw);assert run(timer,raw)==(0,img);ordinary[k]=a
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
 print("STC_S270_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_blob":gitblob(original),"rule_sha256":sha(p.read_bytes()),"variants":meta,"changed":irs["s270"]!=ir,"incremental_change":irs["s270"]!=irs["s269"]}),flush=True)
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
  print("STC_S270_SCORE",json.dumps({"family":lane,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S270_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"profiles":3,"raw":raw_count,"changed":irs["s270"]!=ir,"incremental_change":irs["s270"]!=irs["s269"],"pure_STC":True,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"value-pass",source("rewrite_s270_value.stc"))
 prior=make(c,t,"algebra-pass",source("rewrite_s269_algebra.stc"))
 if lane.startswith("vn-"):generated(c,t,lane,p,prior)
 else:frozen(c,t,lane,p,prior)
