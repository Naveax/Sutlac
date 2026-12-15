"""S276 loop-aware native register-home selection.
Existing register assignments and eligibility/encoding rules are unchanged.
Compare baseline with two bounded static backedge weighting heuristics.
No global allocation or dynamic profile claim."""
import json,os,random,subprocess
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make
from replay_s242 import FROZEN,NAMES,fixture,words_for,sizes,clock_ir,call,stats,RIVALS
from replay_s240 import cpu
from replay_s244 import oracle as frozen_oracle
M=(1<<64)-1
FAMILIES=["dep16","cfg_loop","cfg_backedge","fib_compact","coupled_compact"]
def build(c,t):
 paths={};pins={}
 for weight in (8,32):
  for clock in (False,True):
   name="emit_s276_weighted_clock.stc" if clock else "emit_s276_weighted.stc"
   src=source(name)
   if weight==32:
    assert src.count(b"set q=1+8*arena\n")==1 and src.count(b"set q=65\n")==1
    src=src.replace(b"set q=1+8*arena\n",b"set q=1+32*arena\n").replace(b"set q=65\n",b"set q=257\n")
   tag=f"w{weight}"+("-clock" if clock else "")
   exe=make(c,t,tag,src);ir=parse(c,src)
   # Emitter sources contain arrays; weighting is explicitly disabled for them.
   assert run(exe,ir)==(0,exe.read_bytes()),tag
   paths[tag]=exe;pins[tag]=sha(exe.read_bytes())
 print("STC_S276_EMITTER",json.dumps({"cpu":cpu(),"pins":pins,"fixed_points":4}),flush=True)
 return paths
def executables(c,t,paths,raw):
 baseline=c/"emitter";timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 ordinary={};timed={};meta={}
 marked,ninputs,_=clock_ir(raw)
 for k,em,clk in (("baseline",baseline,timer),("w8",paths["w8"],paths["w8-clock"]),("w32",paths["w32"],paths["w32-clock"])):
  st,img=run(em,raw);assert st==0 and run(clk,raw)==(0,img),(k,"clock parity")
  a=t/(k+"-ordinary");put(a,img);ordinary[k]=a
  st,b=run(clk,marked);assert st==0
  a=t/(k+"-timed");put(a,b);timed[k]=a
  meta[k]={"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b)}
 return ordinary,timed,meta,ninputs
def generated(c,t,lane,paths):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(276000+shard);mode=shard%5;checks=negative=changed=raw_count=0
 for j in range(4):
  count=12+shard%5+j*5;u=rng.getrandbits(64);v=rng.getrandbits(64)
  prefix="let n=input64\nlet a=input64\nlet b=input64\nlet x=a\nlet y=b\nlet i=0\nlet c=1\nlet d=2\nlet e=3\nlet k=0\n"
  cold="set c=c+1\nset d=d+2\nset e=e+3\n"*count
  if mode==0:
   body="while i<n\nset x=x+a\nset y=y^x\nset i=i+1\nend\n"
   def model(n,a,b):
    x,y=a,b
    for i in range(n):x=(x+a)&M;y^=x
    return x^y
  elif mode==1:
   body=f"while i<n\nset x=(x^a)*{u}\nset y=y+x\nset i=i+1\nend\n"
   def model(n,a,b):
    x,y=a,b
    for i in range(n):x=((x^a)*u)&M;y=(y+x)&M
    return x^y
  elif mode==2:
   body="while i<n\nset k=0\nwhile k<3\nset x=x+y\nset y=y^b\nset k=k+1\nend\nset i=i+1\nend\n"
   def model(n,a,b):
    x,y=a,b
    for i in range(n):
     for k in range(3):x=(x+y)&M;y^=b
    return x^y
  elif mode==3:
   body=f"while i<n\nif x<y\nset x=x+{u}\nelse\nset y=y^{v}\nend\nset i=i+1\nend\n"
   def model(n,a,b):
    x,y=a,b
    for i in range(n):
     if x<y:x=(x+u)&M
     else:y^=v
    return x^y
  else:
   body="while i<n\nset x=x^a\nset y=y+b\nset i=i+1\nif i==7\nbreak\nend\nend\n"
   def model(n,a,b):
    x,y=a,b
    for i in range(min(n,7)):x^=a;y=(y+b)&M
    return x^y
  src=prefix+cold+body+"write64 (x^y)+c+d+e\nexit 0\n"
  raw=parse(c,src);ordinary,timed,meta,ninputs=executables(c,t,paths,raw);assert ninputs==3
  changed+=meta["baseline"]["elf_sha256"]!=meta["w8"]["elf_sha256"] or meta["baseline"]["elf_sha256"]!=meta["w32"]["elf_sha256"]
  def want(n,a,b):return pack((model(n,a,b)+6+6*count)&M)
  for n in (0,1,2,7,63,127,257):
   for a,b in ((0,0),(M,M),(1<<63,1),*[tuple(rng.getrandbits(64) for _ in range(2)) for _ in range(5)]):
    data=pack(n,a,b);expected=want(n,a,b)
    for k in ordinary:
     assert run(ordinary[k],data)==(0,expected) and call(timed[k],data,True)[0]==expected,(shard,j,k,n,a,b);checks+=2
  for data in (b"",pack(1),pack(1,2),b"\x01"):
   base=run(ordinary["baseline"],data)
   for k in ("w8","w32"):assert run(ordinary[k],data)==base;negative+=1
  # Two genuinely distinct loop sizes, randomized paired order.
  for n in (127,32749):
   a,b=rng.getrandbits(64),rng.getrandbits(64);data=pack(n,a,b);expected=want(n,a,b);samples={k:[] for k in timed}
   for r in range(36):
    order=list(timed);rng.shuffle(order)
    for k in order:
     got,ns=call(timed[k],data,True);assert got==expected
     if r>=5:samples[k].append(ns)
   scores={k:stats(v) for k,v in samples.items()}
   print("STC_S276_GENERATED_SCORE",json.dumps({"shard":shard,"mode":mode,"case":j,"n":n,"cpu":cpu(),"ir_sha256":sha(raw),"input":data.hex(),"checksum":expected.hex(),"variants":meta,"body":scores,"ratios":{k:scores["baseline"]["median_ns"]/scores[k]["median_ns"] for k in ("w8","w32")}}),flush=True)
   raw_count+=sum(len(v) for v in samples.values())
 # Nonadmitted array/function and ordinary process-intrinsic paths must remain identical.
 for src in ("array a[4]\nlet n=input64\nset a[0]=n\nwrite64 a[0]\nexit 0\n","fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n","let a=input64\nwrite8 a\nexit 0\n"):
  ir=parse(c,src);base=run(c/"emitter",ir)
  for k in paths:assert run(paths[k],ir)==base,(src,k);negative+=1
 print("STC_S276_GENERATED_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"changed_programs":changed,"profiles":8,"raw":raw_count}),flush=True)
def frozen(c,t,lane,paths):
 idx=NAMES.index(lane);original=fixture(lane).encode();raw=parse(c,original)
 ordinary,timed,meta,ninputs=executables(c,t,paths,raw)
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 first=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 corpus=first+final+[words_for(lane,n,rng) for n in (0,1,2,7,63,64,127,256,*[rng.randrange(1025) for _ in range(24)])]
 checks=0
 for w in corpus:
  data=pack(*w);want=pack(frozen_oracle(lane,w));assert len(w)==ninputs
  for k in ordinary:
   assert call(ordinary[k],data,False)==want and call(timed[k],data,True)[0]==want,(lane,k,w);checks+=2
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);timed[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size}
 for w in final:
  data=pack(*w);want=pack(frozen_oracle(lane,w))
  for k,exe in timed.items():assert call(exe,data,True)[0]==want;checks+=1
 print("STC_S276_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_blob":gitblob(original),"ir_sha256":sha(raw),"variants":meta,"changed":{k:meta[k]["elf_sha256"]!=meta["baseline"]["elf_sha256"] for k in ("w8","w32")}}),flush=True)
 raw_count=0
 for pos in (4,3,5):
  w=final[pos];data=pack(*w);want=pack(frozen_oracle(lane,w));samples={k:[] for k in timed}
  for j in range(106):
   order=list(timed);rng.shuffle(order)
   for k in order:
    got,ns=call(timed[k],data,True);assert got==want,(lane,k,pos)
    if j>=5:samples[k].append(ns)
  body={k:stats(v) for k,v in samples.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S276_SCORE",json.dumps({"family":lane,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S276_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"profiles":3,"raw":raw_count,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 paths=build(c,t)
 if lane.startswith("reg-"):generated(c,t,lane,paths)
 else:frozen(c,t,lane,paths)
