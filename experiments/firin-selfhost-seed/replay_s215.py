"""Original corpus replay through self-hosted STC ELF. Python is only independent oracle/driver."""
import os,struct,random,json,time,subprocess,hashlib
from test_stc_lea_muladd import compile_stc,source,put,pack
from s206_gen import generate as matrix_reference
from s200_gen import generate as maps_reference
from s202_gen import compact3
M=(1<<64)-1
def run_lane(lane,compiler,t,pows,oracle):
 def build(name):
  path=t/name;elf=compile_stc(compiler,source(name+".stc"));put(path,elf)
  print("STC_REPLAY_ELF",json.dumps({"name":name,"bytes":len(elf),"sha256":hashlib.sha256(elf).hexdigest()}),flush=True)
  return path
 def run(path,data):
  q=subprocess.run([path],input=data,capture_output=True,timeout=300)
  assert q.returncode==0 and not q.stderr,(path,q.returncode,q.stderr[:300])
  return q.stdout
 def check(path,data,want):
  got=run(path,data);assert len(got)==len(want),(path,len(got),len(want))
  if got!=want:
   i=next(i for i,(a,b) in enumerate(zip(got,want)) if a!=b)
   raise AssertionError((str(path),i,got[i:i+8].hex(),want[i:i+8].hex()))
 def samples(path,data,want):
  values=[]
  for i in range(9):
   start=time.perf_counter_ns();check(path,data,want);ns=time.perf_counter_ns()-start
   if i>=2:values.append(ns)
  return values
 if lane=="matrix":
  path=build("gf2_s216_matrix_replay")
  data=run(path,pack(0,0));assert data==matrix_reference()
  vals=struct.unpack("<8192Q",data);aff=[]
  for base in range(0,8192,64):
   for c in range(8):
    for r in range(8):
     z=0
     for i in range(8):
      for j in range(8):z|=((vals[base+8*c+j]>>(8*r+i))&1)<<(8*(7-i)+j)
     aff.append(z)
  check(path,pack(3,0),pack(*aff))
  rng=random.Random(207);records=[];want=[]
  for d in (0,1):
   for k in range(64):
    for x in (0,M,*[1<<i for i in range(64)],*[rng.getrandbits(64) for _ in range(4)]):
     records.append((0,d,k,x));want.append(oracle(pows,M-(1<<k) if d else 1<<k,x))
  ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  rows=[(n,x) for n in ns for x in (0,1,M,*[rng.getrandbits(64) for _ in range(8)])]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
  for n,x in rows:records.append((1,n,0,x));want.append(oracle(pows,n,x))
  payload=pack(*(v for row in records for v in row));expected=pack(*want)
  for mode in (1,2):check(path,pack(mode,len(records))+payload,expected)
  print("STC_S216_ACCEPT",json.dumps({"matrix_words":len(vals),"affine_words":len(aff),"original_map_rows":8960,"original_run_rows":len(rows),"scalar_oracle":len(records),"affine_scalar_oracle":len(records),"gfni_hardware":"NOT_PORTED","runtime_C":False,"runtime_Python":False}),flush=True)
  # Cold batch including initialization and I/O; not a kernel/frozen comparison.
  for n in (256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   xs=[rng.getrandbits(64) for _ in range(128)]
   p=pack(*(v for x in xs for v in (1,n,0,x)));w=pack(*(oracle(pows,n,x) for x in xs))
   raw={str(mode):samples(path,pack(mode,len(xs))+p,w) for mode in (1,2)}
   print("STC_S216_RAW",json.dumps({"n":str(n),"raw_ns":raw,"scope":"cold batch incl init and IO","count":len(xs)}),flush=True)
 elif lane=="maps":
  gen=build("gf2_s217_maps_generator");engine=build("gf2_s217_maps_runtime")
  tables={}
  for w,b,c in ((2,4,0),(4,4,0),(2,8,0),(3,4,1)):
   expected=compact3() if c else maps_reference(w,b)
   got=run(gen,pack(w,b,c));assert got==expected,(w,b,c,len(got),len(expected))
   tables[w,b,c]=got
   print("STC_S217_TABLE",json.dumps({"width":w,"bits":b,"compact":c,"words":len(got)//8,"sha256":hashlib.sha256(got).hexdigest()}),flush=True)
  ds=(0,1,2,8,16,17,31,32,33,255,256,257,1024,32749,1<<20,2**32-1,2**32,2**32+1,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x5555555555555555,M-3,M-2,M-1,M)
  total=0
  for seed,specs in ((200,((2,4,0,0),(4,4,0,0))),(203,((4,4,0,0),(4,4,0,1),(3,4,1,0),(3,4,1,1)))):
   rng=random.Random(seed)
   rows={(n,i,x) for n in ds for i in (0,1,n,M) for x in (0,1,M,*[rng.getrandbits(64) for _ in range(8)])}
   rows.update(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(4096));rows.update((rng.getrandbits(64),0,rng.getrandbits(64)) for _ in range(4096))
   if seed==203:rows.update((n,0,rng.getrandbits(64)) for k in range(64) for n in (1<<k,M-(1<<k)))
   rows=sorted(rows);payload=pack(*(v for row in rows for v in row));want=pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows))
   for w,b,c,skip in specs:
    data=pack(w,b,c,skip,len(rows))+tables[w,b,c]+payload
    check(engine,data,want);total+=len(rows)
    print("STC_S217_ORACLE",json.dumps({"seed":seed,"width":w,"bits":b,"compact":c,"skip":skip,"rows":len(rows)}),flush=True)
  print("STC_S217_ACCEPT",json.dumps({"table_words":sum(len(x)//8 for x in tables.values()),"runtime_oracle":total,"tab28_runtime":"BLOCKED_ARRAY_ARENA","swar_and_guard_hardware":"OPEN","runtime_C":False}),flush=True)
 elif lane=="xor":
  engine=build("xor_s218_near")
  def floor(n,m,a,b):
   z=0
   while True:
    q,a=divmod(a,m);z+=n*(n-1)//2*q
    q,b=divmod(b,m);z+=n*q
    y=a*n+b
    if y<m:return z
    n,b=divmod(y,m);m,a=a,m
  def xor(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
  def admission(n,x,a):
   if n<2 or not a:return 0
   if a>>63:x=(x+(n-1)*a)&M;a=(-a)&M
   k=a.bit_length()-1
   if k<16:return 0
   h=1<<k;b=a-h;neg=False
   if k<63 and b>h//2:h*=2;b=h-a;neg=True
   if not b or b>65535 or (n-1)*b>=h:return 0
   room=x&(h-1)
   if not neg:room=h-1-room
   return 1 if room>=(n-1)*b else 2
  rng=random.Random(201);rows=set()
  for k in (16,17,24,32,40,48,62,63):
   h=1<<k
   for b in (1,2,3,7,22,255,256,1023,65535,65536):
    for a in (h+b,h-b):
     bound=(h-1)//b+1
     for n in (0,1,2,3,bound-1,bound,bound+1,M):
      for x in (0,h-1,rng.getrandbits(64)):
       rows.add((n,x,a&M));rows.add((n,x,-a&M))
  for _ in range(4096):rows.add(tuple(rng.getrandbits(64) for _ in range(3)))
  rows=sorted(rows);assert len(rows)==11330
  wanted=[(xor(n,x,a),admission(n,x,a)) for n,x,a in rows]
  check(engine,pack(len(rows),*(v for row in rows for v in row)),pack(*(v for row in wanted for v in row)))
  print("STC_S218_ACCEPT",json.dumps({"original_rows":len(rows),"oracle":len(rows),"admission":len(rows),"paths":[sum(k==i for _,k in wanted) for i in range(3)],"fallback":"pure STC wide floor sum, not S195 native opcode","runtime_C":False}),flush=True)
  for n,a in ((32749,0x4000000000000016),(32749,22),(32749,0x9e3779b97f4a7c15)):
   inp=[(n,rng.getrandbits(64),a) for _ in range(128)]
   p=pack(len(inp),*(v for row in inp for v in row));w=pack(*(v for row in inp for v in (xor(*row),admission(*row))))
   print("STC_S218_RAW",json.dumps({"n":n,"stride":hex(a),"raw_ns":samples(engine,p,w),"scope":"cold batch incl IO","count":len(inp)}),flush=True)
 elif lane=="floor":
  engine=build("xor_s220_floor_replay")
  def floor(n,m,a,b):
   z=0
   while True:
    q,a=divmod(a,m);z+=n*(n-1)//2*q
    q,b=divmod(b,m);z+=n*q
    y=a*n+b
    if y<m:return z
    n,b=divmod(y,m);m,a=a,m
  def xor(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
  rng=random.Random(17901)
  rows=[tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(2048)]
  rows += [(rng.randrange(32770),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
  data=pack(*(v for row in rows for v in row));want=pack(*(xor(*row) for row in rows))
  for mode in (0,1,2):check(engine,pack(mode,len(rows))+data,want)
  print("STC_S220_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows)*3,"modes":["plain","reflection","initial_mask"],"runtime_C":False,"runtime_Python":False}),flush=True)
  for n in (32749,1048576,4194304,16777216,1<<40):
   for a in (22,0x9e3779b97f4a7c15,0x123456789abcdef,-0x123456789abcdef&M):
    inp=[(n,rng.getrandbits(64),a) for _ in range(128)]
    data=pack(*(v for row in inp for v in row));want=pack(*(xor(*row) for row in inp))
    raw={str(mode):samples(engine,pack(mode,len(inp))+data,want) for mode in (0,1,2)}
    print("STC_S220_RAW",json.dumps({"n":str(n),"a":hex(a),"raw_ns":raw,"scope":"cold batch incl IO","count":len(inp)}),flush=True)
 else:raise AssertionError(lane)
