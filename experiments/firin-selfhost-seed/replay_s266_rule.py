"""Opt-in native STC full-shape matcher; generated template data is test setup,
not an optimizer dependency at execution. Exact IR admission, no fuzzy pattern."""
import json,random
from test_stc_lea_muladd import source,put,pack,run
from replay_s246_generic import parse,make,passbytes,words
from replay_s238 import sha
from replay_s242 import call
from replay_s240 import cpu
from replay_s265 import oracle
from replay_s245 import power
M=(1<<64)-1
MARK=0x266123456789abc1
def multiplier(name):
 if name.startswith(("chain","register")):return None
 return int(name[8:] if name.startswith("parallel") else name[5:] if name.startswith("super") else name[3:])
def parameterize(src,m,v,original):
 old=str(m).encode();new=str(v).encode()
 if original:
  key=b"*"+old
  assert src.count(key)==1
  return src.replace(key,b"*"+new)
 key=b"let m="+old+b"\n";body=b"*"+old+b"+i"
 assert src.count(key)==src.count(body)==1
 return src.replace(key,b"let m="+new+b"\n").replace(body,b"*"+new+b"+i")
def expected(m,n,a):
 if a in (0,1<<63):
  mat=power([[m,1,m*a&M],[0,1,1],[0,0,1]],n)
  return (7*mat[0][0]+mat[0][2])&M
 t=7
 for i in range(n):t=((t^a)*m+i)&M
 return t
def build_rule(c,t,name,original,candidate):
 m=multiplier(name)
 a=words(parse(c,parameterize(original,m,MARK,True) if m is not None else original))
 b=words(parse(c,parameterize(candidate,m,MARK,False) if m is not None else candidate))
 assert 0<len(a)<=1024 and 0<len(b)<=1024
 pm=1024
 if m is not None:
  assert a.count(MARK)==1 and b.count(MARK)==2
  pm=a.index(MARK);assert pm>=5 and pm%2==1 and a[pm-1]==1
  assert all(i>=5 and i%2==1 and b[i-1]==1 for i,v in enumerate(b) if v==MARK)
 src=source("rewrite_s266_guarded_template.stc")
 for key,v in (("pn",len(a)),("rn",len(b)),("pm",pm),("marker",MARK)):
  old=(f"let {key}="+("1024" if key=="pm" else "0")+"\n").encode()
  assert src.count(old)==1
  src=src.replace(old,f"let {key}={v}\n".encode())
 for key,seq in (("pat",a),("repl",b)):
  old=f"set {key}[0]=0\n".encode();assert src.count(old)==1
  src=src.replace(old,"".join(f"set {key}[{i}]={v}\n" for i,v in enumerate(seq)).encode())
 p=make(c,t,"guarded-rule",src)
 rng=random.Random(266+sum(map(ord,name)));checks=negative=0;unique=set()
 raw=parse(c,original);new=parse(c,candidate)
 assert raw!=new and passbytes(p,raw)==new and passbytes(p,new)==new
 q=words(raw)
 for i in range(len(q)):
  if i==pm:continue
  mut=q[:];mut[i]^=1;v=pack(*mut)
  assert passbytes(p,v)==v;negative+=1
 for v in (b"",raw[:-1],raw+b"x",b"x"*8193,pack(*q,0)):
  assert passbytes(p,v)==v;negative+=1
 if m is not None:
  for mult in (0,1,2,M,1<<63,m,*[rng.getrandbits(64) for _ in range(4)]):
   x=parse(c,parameterize(original,m,mult,True));y=parse(c,parameterize(candidate,m,mult,False))
   assert passbytes(p,x)==y and passbytes(p,y)==y
   st,img=run(c/"emitter",y);assert st==0;exe=t/"parameterized";put(exe,img)
   st,img=run(c/"emitter",x);assert st==0;before=t/"parameter-before";put(before,img)
   for n in (0,1,2,63,64,65,127,257):
    for akey in (0,1<<63,rng.getrandbits(64)):
     data=pack(n,akey);want=pack(expected(mult,n,akey));unique.add((mult,data))
     assert call(exe,data,False)==want and call(before,data,False)==want;checks+=2
   for n in (1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(4)]):
    for akey in (0,1<<63):
     data=pack(n,akey);unique.add((mult,data))
     assert call(exe,data,False)==pack(expected(mult,n,akey));checks+=1
 else:
  st,img=run(c/"emitter",new);assert st==0;exe=t/"guarded-wide";put(exe,img)
  for n in (1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(16)]):
   if name=="register":w=[n,0,0];want=0
   else:
    w=[n,*[rng.getrandbits(64) for _ in range(7)]];w[4]=0
    want=oracle(name,[1,*w[1:]])
   data=pack(*w);unique.add(data)
   assert call(exe,data,False)==pack(want);checks+=1
 print("STC_S266_RULE_ACCEPT",json.dumps({"family":name,"cpu":cpu(),"rule_sha256":sha(p.read_bytes()),"rule_bytes":p.stat().st_size,"parameterized":m is not None,"oracle":checks,"unique_rule_inputs":len(unique),"fallback":negative,"original_ir_sha256":sha(raw),"replacement_ir_sha256":sha(new),"default_pipeline":"OPEN"}),flush=True)
 return p
