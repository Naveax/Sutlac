"""S249 exact original V125/V126/V127 corpora; Python harness only.
V127 native generic pass matches parser-derived full SSA IR shape, never source names."""
import json,random,struct,subprocess,time,statistics,os
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,words,passbytes
from replay_s240 import cpu
M=(1<<64)-1;H=1<<63
PINS={"test_cayley_v125.py":"608a4243b28cb70973c3bba866ff21a62001488b","test_xor_phase_v126.py":"813d38dcdb44a55718979fe32318e05fc51bac82","test_ssa_parity_v127.py":"3da19c02529a86eacdcede8a67be1ab81afeae00"}
def pin(name):
 assert gitblob((ROOT.parent/"firin-native-v118"/name).read_bytes())==PINS[name]
def exe(c,t,name,src):
 img=compile_stc(c,src);path=t/name;put(path,img);return path
def invoke(path,w):
 q=subprocess.run([path],input=pack(*w),capture_output=True,timeout=15)
 assert not q.stderr
 return q.returncode,q.stdout
def mm(x,y):return tuple(tuple(sum(x[j][k]*y[k][l] for k in range(3))&M for l in range(3)) for j in range(3))
def mv(x,v):return tuple(sum(row[j]*v[j] for j in range(3))&M for row in x)
def cayley_oracle(n,a,b,c,i,fib):
 count=max(0,n-i)
 if count:
  p=((1,1,0),(1,0,0),(0,0,1)) if fib else ((3,1,7),(3,6,7),(0,0,1))
  v=(a,b,1)
  while count:
   if count&1:v=mv(p,v)
   count>>=1
   if count:p=mm(p,p)
  a,b=v[:2]
  if fib:c=b
  i=n
 return pack(a,b,c,i,n)
def cayley(c,t,fib):
 pin("test_cayley_v125.py")
 head="let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet i=input64\nwhile i<n\n"
 body="set c=a\nset a=a+b\nset b=c\n" if fib else "set a=a*3+b+7\nset b=b*5+a\n"
 tail="set i=i+1\nend\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 i\nwrite64 n\nexit 0\n"
 orig=exe(c,t,"orig",(head+body+tail).encode());candidate=exe(c,t,"candidate",source("s249_fib.stc" if fib else "s249_coupled.stc"))
 rng=random.Random(125125);rows=[]
 for f in (False,True):
  ns={0,1,2,7,8,9,127,1048576,M}
  ns.update((1<<k)+d for k in range(64) for d in (-1,0,1) if 0<=(1<<k)+d<=M)
  ns.update(rng.getrandbits(64) for _ in range(128))
  for n in sorted(ns):
   for i in (0,1,n,M,rng.getrandbits(64)):
    w=(n,rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64),i)
    if f==fib:rows.append(w)
 bounded=0
 for w in rows:
  want=cayley_oracle(*w,fib)
  assert invoke(candidate,w)==(0,want),(fib,w)
  if max(0,w[0]-w[4])<=2048:assert invoke(orig,w)==(0,want);bounded+=1
 # Explicit bounded positive loops ensure original direct control.
 for n in (0,1,2,7,63,127,1024):
  w=(n,*[rng.getrandbits(64) for _ in range(3)],0);want=cayley_oracle(*w,fib)
  for path in (orig,candidate):assert invoke(path,w)==(0,want)
 print("STC_S249_ACCEPT",json.dumps({"lane":"fib" if fib else "coupled","cpu":cpu(),"historical_rows":len(rows),"original_bounded":bounded,"oracle":len(rows)+bounded+14,"live_words":5,"runtime_C":False,"candidate_sha256":sha(candidate.read_bytes())}),flush=True)
def phase_direct(n,a,i,t,m):
 while i<n:t=((t^a)*m+i)&M;i+=1
 return pack(t,i,n,a)
def phase_oracle(n,a,i,t,m):
 q=(n-i)//16;maps=[]
 for s in range(16):
  p=i&15;A=((1,0,0),(0,1,0),(0,0,1))
  for _ in range(16):
   A=mm(((m,1,((s^a)-s)*m&M),(0,1,1),(0,0,1)),A)
   s=((s^a)*m+p)&15;p=(p+1)&15
  maps.append((s,A))
 v=(t,i,1)
 while q:
  if q&1:v=mv(maps[v[0]&15][1],v)
  q>>=1
  if q:maps=[(maps[s][0],mm(maps[s][1],A)) for s,A in maps]
 return phase_direct(n,a,v[1],v[0],m)
def phase(c,t,shard):
 pin("test_xor_phase_v126.py")
 rng=random.Random(126126);historical=wide=checks=raw=0
 for j,m in enumerate((1,3,7,45,81,1099511628211,M,0,2,6,24)):
  bounded=[];big=[]
  for key in (0,1,3,7,13,15,H,H|13,16,H|16,M,rng.getrandbits(64)):
   for trips in (0,1,1023,1024,1025,32749):
    i=rng.randrange(65536);n=i+trips;v=rng.getrandbits(64);bounded.append((n,key,i,v))
  if m&1:
   for _ in range(32):
    key=rng.randrange(1,16)|(rng.randrange(2)*H);i=rng.randrange(65536);n=M-rng.randrange(65536);v=rng.getrandbits(64);big.append((n,key,i,v))
  if j%4!=shard:continue
  src=("let n=input64\nlet a=input64\nlet i=input64\nlet t=input64\nwhile i<n\nset t=(t^a)*"+str(m)+"+i\nset i=i+1\nend\nwrite64 t\nwrite64 i\nwrite64 n\nwrite64 a\nexit 0\n").encode()
  cand=source("s249_phase.stc");assert cand.count(b"let m=45\n")==1
  cand=cand.replace(b"let m=45\n",f"let m={m}\n".encode())
  paths={"base":exe(c,t,"base-"+str(j),src),"phase":exe(c,t,"phase-"+str(j),cand)}
  for w in bounded:
   want=phase_direct(*w,m)
   for path in paths.values():assert invoke(path,w)==(0,want),(m,w);checks+=1
  for w in big:assert invoke(paths["phase"],w)==(0,phase_oracle(*w,m)),(m,w);checks+=1
  historical+=len(bounded);wide+=len(big)
  for n in (127,32749):
   w=(n,13,0,7);want=phase_direct(*w,m);samples={k:[] for k in paths}
   for k in range(13):
    order=list(paths);random.Random(j*100+k).shuffle(order)
    for label in order:
     start=time.perf_counter_ns();assert invoke(paths[label],w)==(0,want);dt=time.perf_counter_ns()-start
     if k>=2:samples[label].append(dt)
   med={k:statistics.median(v) for k,v in samples.items()};raw+=22
   print("STC_S249_RAW",json.dumps({"cpu":cpu(),"m":str(m),"n":n,"scope":"cold process including IO","raw_ns":samples,"median_ns":med,"speedup":med["base"]/med["phase"]}),flush=True)
 print("STC_S249_ACCEPT",json.dumps({"lane":"phase-"+str(shard),"cpu":cpu(),"historical_rows":historical,"historical_wide":wide,"oracle":checks,"raw":raw,"live_words":4,"runtime_C":False}),flush=True)
HEAD="let n=input64\n"+"".join(f"let {x}=input64\n" for x in "abcdefg")+"let t=n\n"
BODY="set t=t^(((a*b)+(c*d))^((e*f)+(g*n)))\n"
TAIL="write64 t\nwrite64 n\nexit 0\n"
def ssa(c,t):
 pin("test_ssa_parity_v127.py")
 a=words(parse(c,HEAD+TAIL));b=words(parse(c,HEAD+BODY+TAIL));pre=4+18*2;bn=len(b)-len(a);tail=len(a)-pre
 assert a[:3]==b[:3]==[0,0,0] and b[3]==a[3]+bn//2 and a[4:pre]==b[4:pre] and a[pre:]==b[pre+bn:]
 assert len(a)<=128 and bn<=128 and bn>0 and bn%2==0
 src=source("rewrite_s249_ssa.stc")
 for key,v in (("pre",pre),("bn",bn),("tail",tail),("pn",len(a))):
  needle=f"let {key}=0\n".encode();assert src.count(needle)==1;src=src.replace(needle,f"let {key}={v}\n".encode())
 for key,vals in (("pat",a),("body",b[pre:pre+bn])):
  needle=f"set {key}[0]=0\n".encode();assert src.count(needle)==1;src=src.replace(needle,"".join(f"set {key}[{j}]={v}\n" for j,v in enumerate(vals)).encode())
 opt=make(c,t,"ssa-pass",src);rng=random.Random(127127);checks=changed=equal=0
 for count in (0,1,2,3,7,8,9,32,33,128,129,256):
  ir=parse(c,HEAD+BODY*count+TAIL);new=passbytes(opt,ir)
  assert new==parse(c,HEAD+BODY*(count%2)+TAIL)
  assert passbytes(opt,new)==new
  changed+=int(count>=2);equal+=int(count<2)
  paths=[]
  for k,raw in enumerate((ir,new)):
   st,img=run(c/"emitter",raw);assert st==0
   path=t/("ssa-"+str(k));put(path,img);paths.append(path)
  for _ in range(64):
   v=tuple(rng.getrandbits(64) for _ in range(8));n,a,b,cc,d,e,f,g=v
   term=((a*b+cc*d)&M)^((e*f+g*n)&M);want=pack(n^term if count%2 else n,n)
   for path in paths:assert invoke(path,v)==(0,want);checks+=1
 variants=[HEAD+BODY+"set a=a+1\n"+BODY+TAIL,HEAD+"set t=t^(t+a)\n"*2+TAIL,HEAD+"set t=t^(a%b)\n"*2+TAIL,HEAD+BODY+BODY.replace("a*b","a*c")+TAIL]
 rejects=[parse(c,s) for s in variants];ir=parse(c,HEAD+BODY*2+TAIL)
 rejects.extend((ir[:-1],ir+b"x",b"x"*131073,b""))
 q=words(ir)
 for i in range(len(q)):
  mutated=q[:];mutated[i]^=1;rejects.append(pack(*mutated))
 for raw in rejects:assert passbytes(opt,raw)==raw
 print("STC_S249_ACCEPT",json.dumps({"lane":"ssa","cpu":cpu(),"historical_rows":768,"oracle":checks,"rewritten_programs":changed,"unchanged_programs":equal,"negative_and_mutation":len(rejects),"native_pass_sha256":sha(opt.read_bytes()),"runtime_C":False,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="ssa":ssa(c,t)
 elif lane in ("fib","coupled"):cayley(c,t,lane=="fib")
 else:phase(c,t,int(lane.split("-")[1]))
