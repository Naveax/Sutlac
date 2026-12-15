"""S274 scalar CFG pass: constant conditional folding, reachability and target relocation.
No interprocedural or array admission. Independent tests use actual native ELF.
Unknown or malformed IR is returned byte-for-byte."""
import json,os,random
from test_stc_lea_muladd import source,pack,run
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes,words
from replay_s242 import FROZEN,fixture,words_for,split
from replay_s240 import cpu
from replay_s269 import emit
from replay_s244 import oracle as cfg_oracle
M=(1<<64)-1
FAMILIES=["mod_const_3","mod_const_257","mod_runtime_mask","cfg_loop","cfg_backedge"]
def generated(c,t,lane,p):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(274000+shard);mode=shard%5;checks=negative=changed=before=after=0
 prefix="let a=input64\nlet b=input64\nlet x=0\nlet i=0\n"
 # Confirm actual parser comparison opcodes and operand order using native execution.
 for symbol,op in (("<",12),("==",13),("!=",14)):
  src=f"let a=input64\nlet x=0\nif 2{symbol}3\nset x=1\nend\nwrite64 x\nexit 0\n"
  raw=parse(c,src);assert (op,0) in split(raw)[2]
  new=passbytes(p,raw);assert len(new)<len(raw)
  a,_=emit(c,t,"cmp-base",raw);b,_=emit(c,t,"cmp-new",new)
  want=(0,pack(int(symbol!="==")))
  assert run(a,pack(7))==want and run(b,pack(7))==want;checks+=2
 for j in range(20):
  u=rng.getrandbits(64);v=rng.getrandbits(64);k=1+j%9
  if mode==0:
   body=f"if {u}=={u}\nset x=a+b\nelse\nset x=a%0\nend\nif {v}!={v}\nset x=input64\nend\n"
   model=lambda a,b:(a+b)&M
  elif mode==1:
   body=f"if {u}!={u}\nset x=input64\nelse\nif {v}=={v}\nset x=a^b\nelse\nset x=a%0\nend\nend\n"
   model=lambda a,b:a^b
  elif mode==2:
   body=f"while 0<1\nif {u}=={u}\nset x=x+a\nend\nset i=i+1\nif {k}==i\nbreak\nend\nend\n"
   model=lambda a,b:k*a&M
  elif mode==3:
   body=f"while i<{k}\nset i=i+1\nif 0!=0\nset x=a%0\nelse\nif i=={k}\nset x=x+b\nelse\nset x=x+a\nend\nend\nend\n"
   model=lambda a,b:((k-1)*a+b)&M
  else:
   body=f"while 1<0\nset x=input64\nend\nif a<b\nif {u}=={u}\nset x=a-b\nend\nelse\nif {v}!={v}\nset x=a%0\nelse\nset x=b-a\nend\nend\n"
   model=lambda a,b:(a-b if a<b else b-a)&M
  raw=parse(c,prefix+body+"write64 x\nexit 0\n");new=passbytes(p,raw)
  assert len(new)<len(raw),(mode,j,len(raw),len(new))
  # The rewritten branch targets must all be valid in the new native IR.
  assert passbytes(p,new)==new,(mode,j,"non-idempotent")
  a,_=emit(c,t,"original",raw);b,_=emit(c,t,"optimized",new)
  changed+=1;before+=len(raw);after+=len(new)
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(27)]]:
   want=(0,pack(model(x,y)));data=pack(x,y)
   assert run(a,data)==want and run(b,data)==want,(mode,j,x,y);checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data);negative+=1
 # Reachable traps, ordered output and branch remapping after dead blocks.
 effects=[
 ("let a=input64\nlet x=0\nwrite64 9\nif 2<3\nset x=a%0\nelse\nset x=7\nend\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(9)))]),
 ("let a=input64\nlet x=0\nif 2==3\nset x=input64\nend\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(2)))]),
 ("let a=input64\nlet x=0\nif a==0\nif 1==1\nset x=7\nelse\nset x=a%0\nend\nelse\nset x=9\nend\nwrite64 x\nexit 0\n",[(pack(0),(0,pack(7))),(pack(1),(0,pack(9)))])]
 for text,cases in effects:
  raw=parse(c,text);new=passbytes(p,raw);assert len(new)<len(raw)
  a,_=emit(c,t,"effect-original",raw);b,_=emit(c,t,"effect-new",new)
  for data,want in cases:
   assert run(a,data)==want and run(b,data)==want;checks+=2
  for data in (b"",pack(1)):
   assert run(a,data)==run(b,data);negative+=1
 good=parse(c,prefix+"if a<b\nset x=1\nend\nwrite64 x\nexit 0\n")
 w=words(good);q=next(i for i in range(4,len(w),2) if w[i]==15)
 rejects=[b"",good[:-1],good+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]\nexit 0\n"),parse(c,"fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;rejects.append(pack(*v))
 for raw in rejects:assert passbytes(p,raw)==raw;negative+=1
 print("STC_S274_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"programs_changed":changed,"ir_before":before,"ir_after":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p):
 assert lane in FAMILIES
 raw=parse(c,fixture(lane).encode());new=passbytes(p,raw)
 assert len(new)<=len(raw) and passbytes(p,new)==new
 a,_=emit(c,t,"frozen-original",raw);b,_=emit(c,t,"frozen-new",new)
 rng=random.Random(274100+FAMILIES.index(lane));checks=0
 for n in (0,1,2,7,63,64,127,256,*[rng.randrange(1025) for _ in range(24)]):
  w=words_for(lane,n,rng)
  if lane.startswith("mod_"):
   x=w[1];d=w[2] if lane.startswith("mod_runtime") else int(lane.rsplit("_",1)[1]);z=7
   if d==0 and n:want=(75,b"")
   else:
    for i in range(n):z=(((z^x)+i)&M)%d
    want=(0,pack(z))
  else:want=(0,pack(cfg_oracle(lane,w)))
  for exe in (a,b):assert run(exe,pack(*w))==want,(lane,w);checks+=1
 print("STC_S274_FROZEN_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"changed":new!=raw,"ir_before":len(raw),"ir_after":len(new),"rule_sha256":sha(p.read_bytes())}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"cfg-pass",source("rewrite_s274_cfg.stc"))
 if lane.startswith("cfg-"):generated(c,t,lane,p)
 else:frozen(c,t,lane,p)
