"""S296 direct fixed-address immutable literal reads and register IMUL."""
import json,random
from test_stc_lea_muladd import source,pack,run,put,compile_stc,parser
from replay_s238 import sha
from replay_s246_generic import parse
from replay_s242 import clock_ir,call
from replay_s240 import cpu
from replay_s260 import static_ir,check_elf
M=(1<<64)-1
def emitter(c,t,clock=False,old=False):
 name=("emit_s289_static_mul" if old else "emit_s296_static_literal")+("_clock" if clock else "")+".stc"
 src=source(name);img=compile_stc(c,src);path=t/(("old" if old else "new")+("-clock" if clock else "-emitter"));put(path,img)
 st,ir=parser(c,src);assert st==0 and run(path,ir)==(0,img)
 return path
def verify(c,t,shard,old,new,oldclk,newclk):
 rng=random.Random(296000+shard);checks=negative=removed=changed=timed_checks=0
 fingerprints=[]
 for j in range(24):
  size=2+(shard*29+j*17)%509;idx=(shard*13+j*7)%size
  vals=[rng.getrandbits(64) for _ in range(size)]
  mode=j%8
  prefix=f"array a[{size}]\nlet t=input64\nlet x=input64\n"
  # Modes 0-3: valid literal reads, including existing S289 in-place IMUL.
  # Modes 4-6: dynamic, out-of-bounds and trapped access must be byte-identical.
  if mode==0:
   body=f"set t=a[{idx}]\nwrite64 t\n";model=lambda t,x:vals[idx];count=1
  elif mode==1:
   body=f"set t=t*a[{idx}]\nwrite64 t\n";model=lambda t,x:t*vals[idx]&M;count=1
  elif mode==2:
   body=f"if x==0\nset t=a[{idx}]\nelse\nset t=t*a[0]\nend\nwrite64 t\n";model=lambda t,x:vals[idx] if x==0 else t*vals[0]&M;count=2
  elif mode==3:
   body=f"set t=a[{idx}]+a[0]\nwrite64 t\n";model=lambda t,x:(vals[idx]+vals[0])&M;count=2
  elif mode==4:
   body="set t=a[x]\nwrite64 t\n";model=lambda t,x:vals[x] if x<size else None;count=0
  elif mode==5:
   body=f"set t=a[{size}]\nwrite64 t\n";model=lambda t,x:None;count=0
  elif mode==6:
   body="set t=a[x%0]\nwrite64 t\n";model=lambda t,x:None;count=0
  else:
   body=f"set t=t*a[{idx}]\nset t=t+a[{size-1}]\nwrite64 t\n";model=lambda t,x:(t*vals[idx]+vals[size-1])&M;count=2
  src=prefix+body+"exit 0\n";plain=parse(c,src);ir=static_ir(plain,{0:vals});fingerprints.append(sha(ir))
  st,a=run(old,ir);assert st==0
  st,b=run(new,ir);assert st==0 and run(newclk,ir)==(0,b)
  assert len(a)-len(b)==8*count,(shard,j,count,len(a),len(b))
  if not count:assert a==b
  else:changed+=1
  check_elf(a,vals);check_elf(b,vals);removed+=len(a)-len(b)
  pa=t/"old-probe";pb=t/"new-probe";put(pa,a);put(pb,b)
  marked,_,_=clock_ir(plain);marked=static_ir(marked,{0:vals})
  st,ta=run(oldclk,marked);assert st==0
  st,tb=run(newclk,marked);assert st==0 and len(ta)-len(tb)==8*count
  pta=t/"old-timed";ptb=t/"new-timed";put(pta,ta);put(ptb,tb)
  for x in (0,1,size-1,size,M,1<<63,*[rng.getrandbits(64) for _ in range(10)]):
   v=rng.getrandbits(64);data=pack(v,x);y=model(v,x)
   want=(75 if mode==6 else 76,b"") if y is None else (0,pack(y))
   assert run(pa,data)==want and run(pb,data)==want,(shard,j,x,v)
   if y is None:negative+=2
   else:
    checks+=2
    assert call(pta,data,True)[0]==want[1] and call(ptb,data,True)[0]==want[1];timed_checks+=2
  for data in (b"",b"\x01",pack(1)):
   assert run(pa,data)==run(pb,data);negative+=1
 assert len(set(fingerprints))==24 and changed==15
 print("STC_S296_ACCEPT",json.dumps({"shard":shard,"cpu":cpu(),"programs":24,"changed":changed,"oracle":checks+timed_checks,"negative":negative,"removed_bytes":removed,"timed_oracle":timed_checks,"ir_sha256":fingerprints}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 old=emitter(c,t,old=True);new=emitter(c,t);oldclk=emitter(c,t,True,True);newclk=emitter(c,t,True)
 if lane=="gate":
  for s in (0,7,23):verify(c,t,s,old,new,oldclk,newclk)
 else:
  s=int(lane.split("-")[1]);assert 0<=s<24
  verify(c,t,s,old,new,oldclk,newclk)
