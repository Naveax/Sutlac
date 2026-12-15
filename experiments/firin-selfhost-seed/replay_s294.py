"""S294 neutral arithmetic elimination in validated scalar CFG IR, preserving effects."""
import json,random
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha
from replay_s246_generic import parse,make,passbytes,words
from replay_s240 import cpu
from replay_s269 import emit
from replay_s242 import clock_ir,call
M=(1<<64)-1

def components(c,t):
 old=make(c,t,"oldfold",source("rewrite_s282_cfg_fold_expr.stc"))
 new=make(c,t,"identity",source("rewrite_s294_cfg_identity.stc"))
 return old,new
def native_pair(c,t,old,new,src):
 raw=parse(c,src);prev=passbytes(old,raw);nxt=passbytes(new,raw)
 assert len(nxt)<=len(prev)<=len(raw) and passbytes(new,nxt)==nxt
 a,_=emit(c,t,"original",raw);b,_=emit(c,t,"prior",prev);z,img=emit(c,t,"candidate",nxt)
 return raw,prev,nxt,(a,b,z),img

def generated(c,t,shard,old,new):
 rng=random.Random(294000+shard);checks=negative=changed=removed=0
 for i in range(32):
  exprs=["(a+0)","(0+a)","(a-0)","(a*1)","(1*a)","(a^0)","(0^a)","shl64(a,0)","shr64(a,0)","((0+a)*1)^0","(a+(2-2))","(1*((0^a)+0))"]
  expr=exprs[(shard+i)%len(exprs)];v=rng.getrandbits(64);k=1+i%7
  prefix=f"let a=input64\nlet b=input64\nlet t={v}\nlet j=0\n"
  if i%4==0:
   body=f"if a<b\nset t={expr}+t\nelse\nset t={expr}^t\nend\nwrite64 t\n"
   model=lambda a,b:(a+v)&M if a<b else a^v
  elif i%4==1:
   body=f"while j<{k}\nset t=t+{expr}\nset j=j+1\nend\nwrite64 t\n"
   model=lambda a,b:(v+k*a)&M
  elif i%4==2:
   body=f"set t=({expr}^b)\nset a=t+1\nset t={expr}^b\nwrite64 t\n"
   model=lambda a,b:(((a^b)+1)&M)^b
  else:
   body=f"if {expr}==b\nset t=({expr}+0)*1\nend\nwrite64 t\n"
   model=lambda a,b:a if a==b else v
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,prefix+body+"exit 0\n")
  assert len(nxt)<len(prev),(shard,i,expr)
  changed+=1;removed+=len(prev)-len(nxt)
  for a,b in [(0,0),(1,1),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(19)]]:
   data=pack(a,b);want=(0,pack(model(a,b)))
   for exe in paths:assert run(exe,data)==want,(shard,i,a,b);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 effects=[
 ("let x=input64\nwrite64 97\nset x=(0+input64)*1\nwrite64 x\nexit 0\n",[(pack(1,2),(0,pack(97,2)))]),
 ("let x=input64\nwrite64 97\nset x=(x%0)+0\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(97)))]),
 ("let x=input64\nwrite64 97\nset x=1*(x%0)\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(97)))]),
 ("let x=input64\nwrite64 97\nset x=(input64*0)+0\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(97,0,3)))]),
 ("let x=input64\nwrite64 97\nset x=0*(x%0)\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(97)))]),
 ("let x=input64\nwrite64 97\nset x=0-input64\nwrite64 x\nexit 0\n",[(pack(1,2),(0,pack(97,M-1)))]),
 ("let x=input64\nwrite64 97\nset x=0%input64\nwrite64 x\nexit 0\n",[(pack(1,0),(75,pack(97))),(pack(1,2),(0,pack(97,0)))]),
 ("let x=input64\nwrite64 97\nset x=shr64(input64,0)\nwrite64 x\nexit 0\n",[(pack(1,2),(0,pack(97,2)))])]
 for src,cases in effects:
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,src)
  for data,want in cases:
   for exe in paths:assert run(exe,data)==want;checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 raw=parse(c,"let x=input64\nif x==0\nset x=(0+x)*1\nend\nwrite64 x\nexit 0\n")
 w=words(raw);q=next(i for i in range(4,len(w),2) if w[i]==15)
 bad=[b"",raw[:-1],raw+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]+0\nexit 0\n"),parse(c,"fn f(a)\nreturn a+0\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;bad.append(pack(*v))
 for v in bad:assert passbytes(new,v)==v;negative+=1
 print("STC_S294_ACCEPT",json.dumps({"shard":shard,"cpu":cpu(),"programs":changed,"oracle":checks,"negative":negative,"removed_ir_bytes":removed,"pass_sha256":sha(new.read_bytes())}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 old,new=components(c,t)
 if lane=="gate":
  for shard in (0,11,23):generated(c,t,shard,old,new)
 else:
  shard=int(lane.split("-")[1]);assert 0<=shard<24
  generated(c,t,shard,old,new)
