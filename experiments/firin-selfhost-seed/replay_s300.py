"""S300 opt-in CFG power-of-two multiplication lowering."""
import json,random
from test_stc_lea_muladd import source,pack,run
from replay_s238 import sha
from replay_s246_generic import parse,make,passbytes,words
from replay_s294 import native_pair
from replay_s240 import cpu
M=(1<<64)-1

def generated(c,t,shard,old,new):
 rng=random.Random(30000000+shard);checks=negative=removed=0
 for j in range(16):
  k=1+(shard*17+j*11)%63;m=1<<k;v=rng.getrandbits(64)
  expr=[f"a*{m}",f"{m}*a",f"(a+0)*{m}",f"{m}*(a^0)"][j%4]
  prefix=f"let a=input64\nlet b=input64\nlet t={v}\nlet i=0\n"
  if j%4==0:
   body=f"if a<b\nset t=({expr})+t\nelse\nset t=({expr})^t\nend\nwrite64 t\n";model=lambda a,b:((a*m+v)&M) if a<b else ((a*m)&M)^v
  elif j%4==1:
   body=f"while i<3\nset t=t+({expr})\nset i=i+1\nend\nwrite64 t\n";model=lambda a,b:(v+3*a*m)&M
  elif j%4==2:
   body=f"set t=({expr})^b\nwrite64 t\n";model=lambda a,b:((a*m)&M)^b
  else:
   body=f"if ({expr})==b\nset t=({expr})\nend\nwrite64 t\n";model=lambda a,b:b if (a*m)&M==b else v
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,prefix+body+"exit 0\n")
  assert len(nxt)<len(prev),(shard,j,k)
  removed+=len(prev)-len(nxt)
  for a,b in [(0,0),(1,1),(M,M),(1<<63,0),(M,1),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(11)]]:
   data=pack(a,b);want=(0,pack(model(a,b)))
   for exe in paths:assert run(exe,data)==want,(shard,j,a,b);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 effects=[
 ("let x=input64\nwrite64 97\nset x=8*input64\nwrite64 x\nwrite64 input64\nexit 0\n",pack(1,2,3),(0,pack(97,16,3))),
 ("let x=input64\nwrite64 97\nset x=(x%0)*8\nwrite64 x\nexit 0\n",pack(1),(75,pack(97))),
 ("let x=input64\nwrite64 97\nset x=8*(x%0)\nwrite64 x\nexit 0\n",pack(1),(75,pack(97))),
 ("let x=input64\nwrite64 x*3\nwrite64 6*x\nwrite64 x*0\nexit 0\n",pack(M),(0,pack(M-2,M-5,0)))]
 for src,data,want in effects:
  raw,prev,nxt,paths,img=native_pair(c,t,old,new,src)
  for exe in paths:assert run(exe,data)==want;checks+=1
  if "x*3" in src:assert nxt==prev
  for data in (b"",b"\x01"):
   assert run(paths[0],data)==run(paths[1],data)==run(paths[2],data);negative+=1
 raw=parse(c,"let x=input64\nif x==0\nset x=x*8\nend\nwrite64 x\nexit 0\n")
 w=words(raw);q=next(i for i in range(4,len(w),2) if w[i]==15)
 bad=[b"",raw[:-1],raw+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]*8\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;bad.append(pack(*v))
 for x in bad:assert passbytes(new,x)==x;negative+=1
 print("STC_S300_ACCEPT",json.dumps(dict(shard=shard,cpu=cpu(),oracle=checks,negative=negative,removed_ir_bytes=removed,pass_sha256=sha(new.read_bytes()))),flush=True)
