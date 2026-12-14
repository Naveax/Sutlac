"""S250 V123 signed GF2 and V128 exact mask model replay, plus native SSA CLI.
Original sources pinned; Python used only as test harness/oracle."""
import json,random,struct,subprocess,time,statistics,shutil
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,gitblob
from replay_s233 import execute,M
from replay_s246_generic import parse,make,words
from replay_s247 import build_even
from replay_s249 import HEAD,BODY,TAIL
from replay_s240 import cpu
def signed(c,t,pows,oracle,copies):
 assert gitblob((ROOT.parent/"firin-native-v118"/"test_signed_v123.py").read_bytes())=="f65f6f033239099ce08bf12c47980a911d9c7ce9"
 src=source("gf2_s250_signed.stc");assert src.count(b"let copies=1\n")==1
 src=src.replace(b"let copies=1\n",f"let copies={copies}\n".encode())
 img=compile_stc(c,src);path=t/"signed";put(path,img)
 rng=random.Random(123123);rows=[];expected=[];eligible=0
 for cp in (1,2,8,9):
  ns={0,1,255,256,257,32749,M,M-1,M-33,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa,0x0f0f0f0f0f0f0f0f}
  for k in range(8,64):ns.update((1<<k)+d for d in (-257,-256,-33,-1,0,1,33,255,256) if 0<=(1<<k)+d<=M)
  ns.update(rng.getrandbits(64) for _ in range(128))
  for k in range(10,56):ns.add((0xff<<k)|0x5a7)
  for n in sorted(ns):
   for i in (0,1,n,M,rng.getrandbits(64)):
    x=rng.getrandbits(64)
    if cp!=copies:continue
    d=(max(0,n-i)+(cp-1)*n)%M
    rows.append((2,n,i,x));expected.extend((oracle(pows,d,x),n if cp>1 else max(n,i)))
    if 256<d<1<<63 and d%4==3:eligible+=1
 data=pack(*(v for row in rows for v in row));want=pack(*expected)
 for mode in (2,3):execute(path,pack(mode,len(rows))+data,want)
 assert eligible>0
 rng=random.Random(250+copies)
 for n in (32749,0x5555555555555555,0xaaaaaaaaaaaaaaaa,M-33):
  rows2=[(2,n,0,rng.getrandbits(64)) for _ in range(4096)];data=pack(*(v for row in rows2 for v in row))
  want=pack(*(v for _,n,i,x in rows2 for v in (oracle(pows,(copies*n)%M,x),n)))
  raw={"binary":[],"signed":[]}
  for j in range(7):
   order=[("binary",2),("signed",3)];rng.shuffle(order)
   for k,mode in order:
    start=time.perf_counter_ns();execute(path,pack(mode,len(rows2))+data,want);dt=time.perf_counter_ns()-start
    if j>=2:raw[k].append(dt)
  print("STC_S250_RAW",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"n":str(n),"scope":"cold incl STC table init and IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S250_ACCEPT",json.dumps({"lane":"signed-"+str(copies),"cpu":cpu(),"historical_rows":len(rows),"oracle":4*len(rows),"eligible_subset":eligible,"elf_sha256":sha(img),"runtime_C":False,"compiler_flags_equivalence":"OPEN"}),flush=True)
def floor_ref(n,m,a,b):
 z=0
 while True:
  z+=n*(n-1)//2*(a//m)+n*(b//m);a%=m;b%=m
  y=a*n+b
  if y<m:return z&1
  n,b=divmod(y,m);m,a=a,m
def floor(c,t,shard):
 assert gitblob((ROOT.parent/"firin-native-v118"/"test_floor_mask_v128.js").read_bytes())=="b7de77cbfef5bc7ed493a263177774d8010681b6"
 state=0x31415926b8e79a01
 def rnd():
  nonlocal state
  state=(state^(state<<13))&M;state^=state>>7;state=(state^(state<<17))&M;return state
 rows=[]
 for i in range(1024):
  n,a,b=rnd(),rnd(),rnd()
  for j in range(shard,64,4):rows.append((n,j,a,b))
 for n in (0,1,2,3,1048576,1<<63,M-1,M):
  for a in (0,1,2,22,1<<63,M):
   for b in (0,1,1<<63,M):
    for j in range(shard,64,4):rows.append((n,j,a,b))
 assert len(rows)==19456
 img=compile_stc(c,source("floor_s250_mask.stc"));path=t/"floor";put(path,img)
 want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in rows))
 data=pack(*(v for row in rows for v in row))
 for mode in (0,1):execute(path,pack(mode,len(rows))+data,want)
 for data in (pack(2,0),pack(1,1,0,64,0,0)):
  assert run(path,data)==(65,b"")
 rng=random.Random(250+shard)
 for j in (shard,shard+16,shard+32,shard+60):
  cases=[(rng.getrandbits(64),j,rng.getrandbits(64),rng.getrandbits(64)) for _ in range(512)]
  data=pack(*(v for row in cases for v in row));want=pack(*(floor_ref(n,1<<j,a,b) for n,j,a,b in cases));raw={"generic":[],"mask":[]}
  for k in range(7):
   order=[("generic",0),("mask",1)];rng.shuffle(order)
   for label,mode in order:
    start=time.perf_counter_ns();execute(path,pack(mode,len(cases))+data,want);dt=time.perf_counter_ns()-start
    if k>=2:raw[label].append(dt)
  print("STC_S250_RAW",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"j":j,"scope":"cold incl IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 print("STC_S250_ACCEPT",json.dumps({"lane":"floor-"+str(shard),"cpu":cpu(),"historical_rows":len(rows),"oracle":2*len(rows),"negative":2,"elf_sha256":sha(img),"runtime_C":False,"scope":"first normalization mask only"}),flush=True)
def build_ssa(c,t):
 a=words(parse(c,HEAD+TAIL));b=words(parse(c,HEAD+BODY+TAIL));pre=4+18*2;bn=len(b)-len(a);tail=len(a)-pre
 assert a[:3]==b[:3]==[0,0,0] and b[3]==a[3]+bn//2 and a[4:pre]==b[4:pre] and a[pre:]==b[pre+bn:]
 src=source("rewrite_s249_ssa.stc")
 for key,v in (("pre",pre),("bn",bn),("tail",tail),("pn",len(a))):
  needle=f"let {key}=0\n".encode();assert src.count(needle)==1;src=src.replace(needle,f"let {key}={v}\n".encode())
 for key,vals in (("pat",a),("body",b[pre:pre+bn])):
  needle=f"set {key}[0]=0\n".encode();assert src.count(needle)==1;src=src.replace(needle,"".join(f"set {key}[{j}]={v}\n" for j,v in enumerate(vals)).encode())
 p=make(c,t,"ssa",src);assert sha(p.read_bytes())=="e20915022f972dc002c933a7ccba1a633241c346819f883000b5f2e87359be25"
def pipeline(c,t):
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"));build_even(c,bundle);build_ssa(c,bundle)
 names=("lexer","parser","ssa","straight","even","emitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 src=t/"source with spaces.stc";out=t/"native output";drv=ROOT/"sutlac-opt-s250.sh"
 def comp(status=0,digest=pin):
  q=subprocess.run(["/bin/bash",drv,bundle,src,out,digest],capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and out.stat().st_mode&0o777==0o700
 rng=random.Random(250);checks=changed=0
 for count in (0,1,2,3,7,8,9,32,33,128,129,256):
  text=(HEAD+BODY*count+TAIL).encode();src.write_bytes(text);out.unlink(missing_ok=True);comp()
  st,ir=parser(c,text);assert st==0;st,old=run(c/"emitter",ir);assert st==0
  assert (old!=out.read_bytes())==(count>=2)
  changed+=int(count>=2)
  for _ in range(16):
   v=tuple(rng.getrandbits(64) for _ in range(8));n,a,b,cc,d,e,f,g=v;term=((a*b+cc*d)&M)^((e*f+g*n)&M)
   assert run(out,pack(*v))==(0,pack(n^term if count%2 else n,n));checks+=1
 # Composition still admits recurrence; no rerun of old test corpus.
 from replay_s246_generic import loop,model
 src.write_text(loop(38));out.unlink();comp();assert run(out,pack(M,0x123456789))==(0,pack(model(M,0x123456789,38)));checks+=1
 out.unlink();src.write_text("exit 0\n");comp(65,"0"*64);assert not out.exists()
 before=(bundle/"ssa").read_bytes();(bundle/"ssa").write_bytes(before+b"x");comp(65);assert not out.exists();(bundle/"ssa").write_bytes(before)
 out.write_bytes(b"keep");comp(73);assert out.read_bytes()==b"keep"
 print("STC_S250_ACCEPT",json.dumps({"lane":"pipeline","cpu":cpu(),"rewritten":changed,"oracle":checks,"negative":3,"manifest_sha256":pin,"python_at_compile_time":False,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pipeline":pipeline(c,t)
 elif lane.startswith("signed-"):signed(c,t,pows,oracle,int(lane.split("-")[1]))
 else:floor(c,t,int(lane.split("-")[1]))
