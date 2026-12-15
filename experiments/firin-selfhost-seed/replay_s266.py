"""S266 two Reuse4 repairs and 24 guarded native IR rewrite/benchmark lanes.
Original frozen inputs and five rivals unchanged; no default pipeline claim."""
import json,os,random,subprocess
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
M=(1<<64)-1
FAMILIES=["chain3","chain6","chain12","register","parallel23","parallel29","parallel33","parallel39","parallel43","parallel49","parallel75","parallel77","lea7","lea11","lea13","lea17","lea19","lea21","lea37","lea41","lea73","super45","super81","dep1","reuse4"]
def oracle(name,w):
 n=w[0]
 if name=="register":
  a,b=w[1:];t=0
  for _ in range(n):
   t=((t+a)&M)^b
   a,b=(a+b)&M,a
  return t
 if name.startswith("chain"):
  t,*values=w[1:]
  for _ in range(n):
   for j in range(int(name[5:])):
    v=values[j%6];op=j%6
    t=((t+v) if op in (0,4) else (t^v) if op in (1,5) else (t*v) if op==2 else (t-v))&M
  return t
 if name=="reuse4":
  k,v=w[1:];assert k<4096;t=7
  for _ in range(n):t=((((t+v)&M)^v)*v-v)&M
  return t
 a=w[1];m=int(name[8:] if name.startswith("parallel") else name[5:] if name.startswith("super") else name[3:]);t=7
 for i in range(n):t=((t^a)*m+i)&M
 return t
def run_lane(lane,c,t,pows,gf2_oracle):
 assert lane in FAMILIES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 original=fixture(lane).encode();sources={"original":original}
 rule=None
 if lane=="reuse4":
  sources["s246"]=source("s246_reuse4.stc")
  for u in (2,4):sources[f"u{u}"]=source(f"s266_{lane}_u{u}.stc")
 else:
  from replay_s266_rule import build_rule
  sources["guarded"]=source(f"s266_{lane}.stc")
  rule=build_rule(c,t,lane,original,sources["guarded"])
 ordinary={};paths={};meta={};inputs=None
 for k,src in sources.items():
  st,ir=parser(c,src);assert st==0,(k,"parser",st)
  if k=="guarded":
   from replay_s246_generic import passbytes
   status,orig_ir=parser(c,original);assert status==0
   lowered=passbytes(rule,orig_ir);assert lowered==ir;ir=lowered
  st,img=run(c/"emitter",ir);assert st==0 and run(timer,ir)==(0,img)
  marked,ninputs,_=clock_ir(ir)
  if inputs is None:inputs=ninputs
  assert inputs==ninputs
  st,timed=run(timer,marked);assert st==0
  ordinary[k]=t/(k+"-ordinary");put(ordinary[k],img)
  paths[k]=t/(k+"-timed");put(paths[k],timed)
  meta[k]={"source_sha256":sha(src),"source_blob":gitblob(src),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(timed),"clock_bytes":len(timed)}
 if lane=="reuse4":assert meta["u2"]["elf_sha256"]!=meta["u4"]["elf_sha256"]
 else:assert meta["original"]["elf_sha256"]!=meta["guarded"]["elf_sha256"]
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 prior=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in prior+final})==12
 corpus=prior+final+[words_for(lane,n,rng) for n in (0,1,2,3,4,5,7,8,15,16,63,64,65,127,128,*[rng.randrange(513) for _ in range(64)])]
 # Exercise wraparound keys and accumulator states, but keep iteration count bounded.
 for n in (0,1,3,4,5,63,64,65):
  for v in (0,1,M,1<<63):
   w=words_for(lane,n,rng)
   for j in range(1,len(w)):w[j]=v
   if lane=="reuse4":w[1]=v%4096
   corpus.append(w)
 checks=negative=0
 for w in corpus:
  assert len(w)==inputs;data=pack(*w);want=pack(oracle(lane,w))
  for k,p in ordinary.items():assert call(p,data,False)==want,(k,w);checks+=1
  for k,p in paths.items():assert call(p,data,True)[0]==want,(k,w);checks+=1
 if lane=="reuse4":
  for n in (0,1,4):
   for k in (4096,M,1<<63):
    data=pack(n,k,7)
    for name,p in ordinary.items():
     q=subprocess.run([p],input=data,capture_output=True,timeout=30)
     assert (q.returncode,q.stdout,q.stderr)==(76,b"",b""),(name,q.returncode)
     negative+=1
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size,"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
 print("STC_S266_FAMILY",json.dumps({"family":lane,"index":idx,"cpu":cpu(),"source_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip(),"fixture_blob":gitblob((FROZEN/"fixtures.py").read_bytes()),"reference_c_blob":gitblob((FROZEN/"reference.c").read_bytes()),"reference_rs_blob":gitblob((FROZEN/"reference.rs").read_bytes()),"variants":meta,"scope":"cold body clock, input/output excluded, all native STC candidates"}),flush=True)
 for w in final:
  data=pack(*w);want=pack(oracle(lane,w))
  for k,p in paths.items():assert call(p,data,True)[0]==want,(k,w);checks+=1
 raw_count=0
 for pos in (4,3,5):
  w=final[pos];data=pack(*w);want=pack(oracle(lane,w));raw={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(k,pos)
    if j>=5:raw[k].append(ns)
  body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  scores={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S266_SCORE",json.dumps({"family":lane,"n":str(w[0]),"position":pos,"cpu":cpu(),"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()},"internal":{k:body["original"]["median_ns"]/body[k]["median_ns"] for k in ordinary if k!="original"}}),flush=True)
  raw_count+=sum(len(v) for v in raw.values())
 print("STC_S266_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"unique_inputs":len({pack(*w) for w in corpus}),"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"generic_rewrite":"OPEN","production":False}),flush=True)
