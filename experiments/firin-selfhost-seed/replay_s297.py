import json,os,random,subprocess
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
M=(1<<64)-1
from generate_s297 import FAMILIES,PLAN,geometry,candidate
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
def compile_pair(c,t,family,variant):
 timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 sources={"original":fixture(family).encode(),"s265":source(f"s265_{family}_u4.stc"),"s297":candidate(variant)}
 ordinary={};paths={};meta={};inputs=None
 for k,src in sources.items():
  st,ir=parser(c,src);assert st==0,(variant,k,"parser",st)
  st,img=run(c/"emitter",ir);assert st==0 and run(timer,ir)==(0,img)
  marked,ni,_=clock_ir(ir)
  if inputs is None:inputs=ni
  assert ni==inputs
  st,timed=run(timer,marked);assert st==0
  ordinary[k]=t/(k+"-ordinary");put(ordinary[k],img)
  paths[k]=t/(k+"-timed");put(paths[k],timed)
  meta[k]={"source_blob":gitblob(src),"ir_sha256":sha(ir),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(timed)}
 assert meta["s297"]["source_blob"]!=meta["s265"]["source_blob"]
 return ordinary,paths,meta,inputs

def corpus_check(family,ordinary,paths,corpus,inputs):
 checks=negative=0
 for w in corpus:
  assert len(w)==inputs;data=pack(*w);want=pack(oracle(family,w))
  for k,p in ordinary.items():assert call(p,data,False)==want,(family,k,w);checks+=1
  for k,p in paths.items():assert call(p,data,True)[0]==want,(family,k,w);checks+=1
 for data in (b"",b"\x01",pack(1)):
  want=run(ordinary["original"],data);assert want[0]!=0
  for p in ordinary.values():assert run(p,data)==want;negative+=1
 return checks,negative

def regression(c,t,variant,gate=False):
 family,w,mode=geometry(variant)
 ordinary,paths,meta,inputs=compile_pair(c,t,family,variant)
 rng=random.Random(292000+PLAN.index(variant)+(100000 if gate else 0))
 ns={0,1,2,w-1,w,w+1,2*w-1,2*w,2*w+1,3*w-1,3*w,3*w+1,63,64,65,127,128,129,255,256,257}
 corpus=[words_for(family,n,rng) for n in sorted(ns)]
 for n in (0,1,w-1,w,w+1,2*w+1,63,127):
  for v in (0,1,M,1<<63):
   a=words_for(family,n,rng)
   for j in range(1,len(a)):a[j]=v
   corpus.append(a)
 corpus += [words_for(family,rng.randrange(513),rng) for _ in range(64)]
 checks,negative=corpus_check(family,ordinary,paths,corpus,inputs)
 print("STC_S297_REGRESSION",json.dumps({"lane":variant,"gate":gate,"cpu":cpu(),"family":family,"width":w,"mode":mode,"oracle":checks,"negative":negative,"unique_inputs":len({pack(*v) for v in corpus}),"variants":meta}),flush=True)

def run_lane(lane,c,t,pows,gf2_oracle):
 if lane.startswith("gate-"):
  family=lane[5:];assert family in FAMILIES
  assert len({candidate(f"{family}-g{i}") for i in range(24)})==24
  for i in (0,11,23):regression(c,t,f"{family}-g{i}",True)
  return
 if lane.startswith("reg-"):return regression(c,t,lane[4:])
 assert lane in PLAN
 family,w,mode=geometry(lane);idx=NAMES.index(family)
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 ordinary,paths,meta,inputs=compile_pair(c,t,family,lane)
 rng=random.Random(35035+idx);tr,ho,fin=sizes(family)
 prior=[words_for(family,n,rng) for n in (*tr,*ho)];final=[words_for(family,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in prior+final})==12
 checks,negative=corpus_check(family,ordinary,paths,prior+final,inputs)
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size,"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
 for data in (pack(*v) for v in final):
  for k,p in paths.items():assert call(p,data,True)[0]==call(ordinary["original"],data,False);checks+=1
 print("STC_S297_FAMILY",json.dumps({"lane":lane,"family":family,"width":w,"mode":mode,"cpu":cpu(),"variants":meta,"changed_elf":meta["s297"]["elf_sha256"]!=meta["s265"]["elf_sha256"],"fixture_blob":gitblob((FROZEN/"fixtures.py").read_bytes()),"reference_c_blob":gitblob((FROZEN/"reference.c").read_bytes()),"reference_rs_blob":gitblob((FROZEN/"reference.rs").read_bytes()),"scope":"frozen body; I/O excluded"}),flush=True)
 raw_count=0
 for pos in (4,3,5):
  data=pack(*final[pos]);want=pack(oracle(family,final[pos]));raw={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(lane,k,pos)
    if j>=5:raw[k].append(ns)
  body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S297_SCORE",json.dumps({"lane":lane,"family":family,"width":w,"mode":mode,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()},"paired":body["s265"]["median_ns"]/body["s297"]["median_ns"]}),flush=True)
  raw_count+=sum(len(v) for v in raw.values())
 print("STC_S297_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"runtime_init":False}),flush=True)
