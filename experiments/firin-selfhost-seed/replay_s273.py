"""S273 extend native value pass to immediate shifts and modulo.
Unknown/zero divisors remain observable even in dead stores. Residual modulo
is conservatively treated as potentially trapping by reverse liveness.
Python only constructs independent test inputs and reference semantics."""
import json,os,random
from test_stc_lea_muladd import source,pack,run
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes,words
from replay_s242 import FROZEN,call,fixture,words_for
from replay_s240 import cpu
from replay_s269 import emit
M=(1<<64)-1
FAMILIES=["mod_const_3","mod_const_257","mod_const_65537","mod_runtime_mask","mod_runtime_wide"]
def generated(c,t,lane,p,prior):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(273000+shard);mode=shard%5;checks=negative=changed=0;before=after=0
 # Confirm exact parser opcode identity rather than assuming it.
 for expr,op,arg in (("shl64(a,7)",25,7),("shr64(a,7)",26,7),("a%7",24,0)):
  raw=parse(c,"let a=input64\nwrite64 "+expr+"\nexit 0\n");w=words(raw)
  assert (op,arg) in list(zip(w[4::2],w[5::2])),(expr,w)
 base="let a=input64\nlet b=input64\nlet x=0\nlet y=0\nlet z=0\n"
 for j in range(20):
  k=(0,1,7,31,32,63)[j%6];u=rng.getrandbits(64);d=(1,2,3,7,257,1<<63,M)[j%7]
  if mode==0:
   body=f"set x=shl64({u},{k})\nset y=shr64({u},{k})\nset z=x^y\n"
   model=lambda a,b:((u<<k)&M)^(u>>k)
  elif mode==1:
   body=f"set x=shl64(a,{k})\nset y=shl64(a,{k})\nset z=x^y\n"
   model=lambda a,b:0
  elif mode==2:
   body=f"set x={u}%{d}\nset y=a%1\nset z=x+y\n"
   model=lambda a,b:u%d
  elif mode==3:
   body=f"set x=shr64(a,{k})\nset y=x\nset a=a+{u}\nset z=y^shr64(a,{k})\n"
   model=lambda a,b:(a>>k)^(((a+u)&M)>>k)
  else:
   body=f"set x=shl64(a,{k})\nset y=shr64(b,{k})\nset x=shl64(b,{k})\nset z=x^y\n"
   model=lambda a,b:((b<<k)&M)^(b>>k)
  raw=parse(c,base+body+"write64 z\nexit 0\n");new=passbytes(p,raw)
  assert passbytes(prior,raw)==raw and len(new)<=len(raw)
  changed+=new!=raw;before+=len(raw);after+=len(new)
  a,_=emit(c,t,"original",raw);b,_=emit(c,t,"optimized",new)
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(27)]]:
   data=pack(x,y);want=pack(model(x,y))
   assert call(a,data,False)==want and call(b,data,False)==want,(mode,j,x,y);checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data);negative+=1
 assert changed>0,(mode,shard)
 # Observable faults and reads: prefix output must survive a modulo-zero trap.
 effects=[
 ("let a=input64\nlet b=0\nwrite64 9\nset b=a%0\nset b=7\nwrite64 b\nexit 0\n",[(pack(1),(75,pack(9)))]),
 ("let a=input64\nlet b=input64\nlet x=0\nwrite64 9\nset x=a%b\nset x=7\nwrite64 x\nexit 0\n",[(pack(13,0),(75,pack(9))),(pack(13,3),(0,pack(9,7)))]),
 ("let a=input64\nlet x=0\nset x=input64%1\nset x=7\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(7,3)))]),
 ("let a=input64\nlet x=0\nset x=shl64(input64,0)\nset x=7\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(7,3)))]),
 ("let a=input64\nlet b=input64\nlet x=0\nset x=a%b\nwrite64 x\nset b=0\nset x=a%b\nexit 0\n",[(pack(13,3),(75,pack(1))),(pack(13,0),(75,b""))]),
 ("let a=input64\nlet x=0\nset x=(a%0)*0\nwrite64 x\nexit 0\n",[(pack(1),(75,b""))])]
 for text,cases in effects:
  raw=parse(c,text);new=passbytes(p,raw)
  a,_=emit(c,t,"effect-original",raw);b,_=emit(c,t,"effect-new",new)
  for data,want in cases:
   assert run(a,data)==want and run(b,data)==want,(text,data);checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data);negative+=1
 rejects=[parse(c,x) for x in ("array a[16]\nlet n=input64\nwrite64 a[n]\nexit 0\n","let n=input64\nwhile 0<n\nset n=n-1\nend\nwrite64 n\nexit 0\n","fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 good=parse(c,"let a=input64\nwrite64 shl64(a,1)\nexit 0\n");w=words(good);idx=next(i for i in range(4,len(w),2) if w[i]==25);w[idx+1]=64
 rejects.extend((pack(*w),b"",good[:-1],good+b"x",b"x"*65537,pack(0,0,0,2,25,1,10,0),pack(0,0,0,4,1,1,1,2,24,1,10,0)))
 for raw in rejects:assert passbytes(p,raw)==raw;negative+=1
 print("STC_S273_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"programs_changed":changed,"ir_before":before,"ir_after":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p):
 # CFG remains explicitly unsupported; no claim that a loop was optimized.
 assert lane in FAMILIES
 raw=parse(c,fixture(lane).encode());assert passbytes(p,raw)==raw
 exe,_=emit(c,t,"frozen",raw);rng=random.Random(273100+FAMILIES.index(lane));checks=0
 for n in (0,1,2,7,63,64,127,256,*[rng.randrange(1025) for _ in range(24)]):
  w=words_for(lane,n,rng);a=w[1];d=w[2] if lane.startswith("mod_runtime") else int(lane.rsplit("_",1)[1]);z=7
  if d==0 and n:want=(75,b"")
  else:
   for i in range(n):z=(((z^a)+i)&M)%d
   want=(0,pack(z))
  assert run(exe,pack(*w))==want,(lane,w);checks+=1
 print("STC_S273_CFG_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"fallback":1,"rule_sha256":sha(p.read_bytes()),"cfg_optimizer":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"shift-mod-pass",source("rewrite_s273_shift_mod.stc"))
 if lane.startswith("arith-"):
  prior=make(c,t,"old-pass",source("rewrite_s271_hash_value.stc"))
  generated(c,t,lane,p,prior)
 else:frozen(c,t,lane,p)
