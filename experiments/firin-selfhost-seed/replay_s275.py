"""S275 conservative native backward CFG liveness.
For each local, propagate live-in from every read over actual predecessor
edges, stopping at definitions. Remove only dead pure assignments.
One sweep is deliberately conservative: reads in removed expressions may
keep other definitions alive until a later pass. Declarations, input,
residual modulo and output remain observable."""
import json,os,random
from test_stc_lea_muladd import source,pack,run
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes,words
from replay_s242 import FROZEN,fixture,words_for,split
from replay_s240 import cpu
from replay_s269 import emit
from replay_s244 import oracle as frozen_oracle
M=(1<<64)-1
FAMILIES=["cfg_loop","cfg_backedge","affine_multi","fib_compact","coupled_compact"]
def generated(c,t,lane,p,cfg):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(275000+shard);mode=shard%5;checks=negative=changed=before=after=0
 prefix="let a=input64\nlet b=input64\nlet x=0\nlet y=0\nlet i=0\nlet z=0\n"
 for j in range(20):
  u=rng.getrandbits(64);v=rng.getrandbits(64);k=1+j%11
  if mode==0:
   body=f"set x=a*{u}\nif a<b\nset x=a+b\nelse\nset x=a^b\nend\nset y=b*{v}\nwrite64 x\n"
   model=lambda a,b:pack((a+b)&M if a<b else a^b)
  elif mode==1:
   body=f"set x=a*{u}\nif a<b\nwrite64 x\nelse\nset x=b+{v}\nwrite64 x\nend\nset x=0\nset y=a+b\nwrite64 b\n"
   model=lambda a,b:pack((a*u)&M if a<b else (b+v)&M,b)
  elif mode==2:
   body=f"set x=a\nwhile i<{k}\nset y=x*{u}\nset x=x+b\nset i=i+1\nend\nset z=x*{v}\nwrite64 x\n"
   model=lambda a,b:pack((a+k*b)&M)
  elif mode==3:
   body=f"set x=a\nwhile i<{k}\nset y=x*{u}\nset i=i+1\nif i=={k}\nbreak\nend\nset x=x+b\nend\nset z=y\nset x=0\nwrite64 z\n"
   model=lambda a,b:pack(((a+(k-1)*b)*u)&M)
  else:
   body=f"set x=a*{u}\nif a<b\nset x=b\nend\nset y=x*{v}\nset z=y\nset y=0\nwrite64 z\n"
   model=lambda a,b:pack(((b if a<b else a*u)*v)&M)
  raw=parse(c,prefix+body+"exit 0\n");base=passbytes(cfg,raw);new=passbytes(p,base)
  assert len(new)<len(base),(mode,j,len(base),len(new))
  # Repeated passes converge monotonically; no output growth.
  cur=new
  for _ in range(8):
   nxt=passbytes(p,cur);assert len(nxt)<=len(cur)
   if nxt==cur:break
   cur=nxt
  a,_=emit(c,t,"original",raw);b,_=emit(c,t,"cfg",base);d,_=emit(c,t,"optimized",new);e,_=emit(c,t,"fixed",cur)
  changed+=1;before+=len(base);after+=len(new)
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(19)]]:
   data=pack(x,y);want=(0,model(x,y))
   for exe in (a,b,d,e):assert run(exe,data)==want,(mode,j,x,y);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(d,data)==run(e,data);negative+=1
 effects=[
 ("let a=input64\nlet x=0\nset x=input64\nset x=7\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(3)))]),
 ("let a=input64\nlet x=0\nwrite64 9\nset x=a%0\nset x=7\nexit 0\n",[(pack(1),(75,pack(9)))]),
 ("let a=input64\nlet x=0\nlet i=0\nset x=a\nwhile i<3\nwrite64 x\nset x=x+1\nset i=i+1\nend\nexit 0\n",[(pack(7),(0,pack(7,8,9)))]),
 ("let a=input64\nlet x=0\nset x=9\nif a==0\nset x=7\nend\nwrite64 x\nexit 0\n",[(pack(0),(0,pack(7))),(pack(1),(0,pack(9)))]),
 ("let a=input64\nlet x=0\nif a==0\nset x=input64\nelse\nset x=1\nend\nset x=0\nwrite64 input64\nexit 0\n",[(pack(0,2,3),(0,pack(3))),(pack(1,2,3),(0,pack(2)))])]
 for text,cases in effects:
  raw=parse(c,text);new=passbytes(p,passbytes(cfg,raw))
  a,_=emit(c,t,"effect-original",raw);b,_=emit(c,t,"effect-new",new)
  for data,want in cases:
   assert run(a,data)==want and run(b,data)==want;checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data);negative+=1
 good=parse(c,prefix+"if a<b\nset x=1\nend\nwrite64 x\nexit 0\n")
 w=words(good);q=next(i for i in range(4,len(w),2) if w[i]==15)
 rejects=[b"",good[:-1],good+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]\nexit 0\n"),parse(c,"fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;rejects.append(pack(*v))
 for raw in rejects:assert passbytes(p,raw)==raw;negative+=1
 print("STC_S275_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"programs_changed":changed,"ir_before":before,"ir_after":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p,cfg):
 assert lane in FAMILIES
 raw=parse(c,fixture(lane).encode());base=passbytes(cfg,raw);new=passbytes(p,base)
 assert len(new)<=len(base)<=len(raw)
 a,_=emit(c,t,"frozen-original",raw);b,_=emit(c,t,"frozen-new",new)
 rng=random.Random(275100+FAMILIES.index(lane));checks=0
 for n in (0,1,2,7,63,64,127,256,*[rng.randrange(1025) for _ in range(24)]):
  w=words_for(lane,n,rng);want=(0,pack(frozen_oracle(lane,w)))
  for exe in (a,b):assert run(exe,pack(*w))==want,(lane,w);checks+=1
 print("STC_S275_FROZEN_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"changed":new!=base,"ir_before":len(base),"ir_after":len(new),"rule_sha256":sha(p.read_bytes())}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"cfg-live-pass",source("rewrite_s275_liveness.stc"))
 cfg=make(c,t,"cfg-fold-pass",source("rewrite_s274_cfg.stc"))
 if lane.startswith("live-"):generated(c,t,lane,p,cfg)
 else:frozen(c,t,lane,p,cfg)
