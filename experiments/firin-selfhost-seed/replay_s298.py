"""S298 general scalar CFG local cancellation; no effectful operand deletion."""
import json,random
from test_stc_lea_muladd import source,pack,run
from replay_s238 import sha
from replay_s246_generic import parse,make,passbytes,words
from replay_s240 import cpu
from replay_s294 import native_pair
M=(1<<64)-1

def generated(c,t,shard,old,new):
 rng=random.Random(298000+shard);checks=negative=removed=changed=0
 exprs=["(a^a)","(a-a)","(a*0)","(0*a)","((a+0)^a)","((1*a)-(0+a))","((a^0)*(2-2))","(0*shr64(a,0))","((a-a)+(b^b))","((a^a)*b)","((a+0)^((0+a)*1))","((a-a)^0)"]
 for i in range(32):
  expr=exprs[(shard+i)%len(exprs)];v=rng.getrandbits(64);k=1+i%7
  prefix=f"let a=input64\nlet b=input64\nlet t={v}\nlet j=0\n"
  if i%4==0:
   body=f"if a<b\nset t={expr}+t\nelse\nset t={expr}^t\nend\nwrite64 t\n";model=lambda a,b:v
  elif i%4==1:
   body=f"while j<{k}\nset t=t+{expr}\nset a=a+1\nset j=j+1\nend\nwrite64 t\n";model=lambda a,b:v
  elif i%4==2:
   body=f"set t={expr}+b\nset a=t+1\nset t={expr}^b\nwrite64 t\n";model=lambda a,b:b
  else:
   body=f"if {expr}==b\nset t=({expr}+0)*1\nend\nwrite64 t\n";model=lambda a,b:0 if b==0 else v
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,prefix+body+"exit 0\n")
  changed+=len(nxt)<len(prev);removed+=len(prev)-len(nxt)
  for a,b in [(0,0),(1,1),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(19)]]:
   data=pack(a,b);want=(0,pack(model(a,b)))
   for exe in paths:assert run(exe,data)==want,(shard,i,a,b);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 assert changed>0 and removed>0
 effects=[
 ("let x=input64\nwrite64 97\nset x=input64^input64\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3,4),(0,pack(97,1,4)))]),
 ("let x=input64\nwrite64 97\nset x=input64-input64\nwrite64 x\nexit 0\n",[(pack(1,2,3),(0,pack(97,M)))]),
 ("let x=input64\nwrite64 97\nset x=0*input64\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(97,0,3)))]),
 ("let x=input64\nwrite64 97\nset x=(x%0)*0\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(97)))]),
 ("let x=input64\nwrite64 97\nset x=0*(x%0)\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(97)))]),
 ("let x=input64\nlet y=input64\nwrite64 x^y\nwrite64 x-y\nexit 0\n",[(pack(2,3),(0,pack(1,M)))]),
 ("let x=input64\nwrite64 (x+1)^x\nwrite64 (x%2)^x\nexit 0\n",[(pack(2),(0,pack(1,2)))]),
 ("let x=input64\nwrite64 shl64(x,1)^x\nwrite64 shr64(x,1)^x\nexit 0\n",[(pack(3),(0,pack(5,2)))])]
 for src,cases in effects:
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,src)
  for data,want in cases:
   for exe in paths:assert run(exe,data)==want,(src,data,want);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 raw=parse(c,"let x=input64\nif x==0\nset x=x^x\nend\nwrite64 x\nexit 0\n")
 w=words(raw);q=next(i for i in range(4,len(w),2) if w[i]==15)
 bad=[b"",raw[:-1],raw+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]^a[i]\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;bad.append(pack(*v))
 for v in bad:assert passbytes(new,v)==v;negative+=1
 print("STC_S298_ACCEPT",json.dumps({"shard":shard,"cpu":cpu(),"programs":changed,"oracle":checks,"negative":negative,"removed_ir_bytes":removed,"pass_sha256":sha(new.read_bytes())}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 old=make(c,t,"identity",source("rewrite_s294_cfg_identity.stc"))
 new=make(c,t,"localcancel",source("rewrite_s298_cfg_local_cancel.stc"))
 if lane=="gate":
  for shard in (0,11,23):generated(c,t,shard,old,new)
 else:
  shard=int(lane.split("-")[1]);assert 0<=shard<24
  generated(c,t,shard,old,new)
