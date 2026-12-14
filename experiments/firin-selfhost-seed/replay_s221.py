"""S181/S183/S185 original input replay, self-hosted STC candidates only."""
import os,struct,random,json,time,subprocess,hashlib
from test_stc_lea_muladd import compile_stc,source,put,pack,ROOT
from s206_gen import generate as matrix_reference
from s200_gen import generate as map_reference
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
 def sample(path,data,want):
  result=[]
  for i in range(9):
   start=time.perf_counter_ns();check(path,data,want);ns=time.perf_counter_ns()-start
   if i>=2:result.append(ns)
  return result
 if lane=="period":
  path=build("xor_s221_period_replay")
  def floor(n,m,a,b):
   z=0
   while True:
    q,a=divmod(a,m);z+=n*(n-1)//2*q
    q,b=divmod(b,m);z+=n*q
    y=a*n+b
    if y<m:return z
    n,b=divmod(y,m);m,a=a,m
  def xor(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
  rng=random.Random(181);rows=set()
  for n in (0,1,2,3,127,256,32749,32768,32769,1<<32,1<<63,M):
   for k in range(64):
    for a in (1<<k,(-(1<<k))&M):rows.add((n,rng.getrandbits(64),a))
  for _ in range(4096):rows.add(tuple(rng.getrandbits(64) for _ in range(3)))
  for _ in range(2048):rows.add((rng.randrange(32770),rng.getrandbits(64),rng.getrandbits(64)))
  rows=sorted(rows);assert len(rows)==7680
  data=pack(*(v for row in rows for v in row));want=pack(*(xor(*row) for row in rows))
  for mode in range(4):check(path,pack(mode,len(rows))+data,want)
  print("STC_S221_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows)*4,"modes":["normal","period","complement","reverse"],"runtime_C":False}),flush=True)
  for n in (127,32749,1048576,4194304,16777216,1<<40,M):
   for a in (3,22,(-3)&M,0x9e3779b97f4a7c15,0x123456789abcdef):
    inp=[(n,rng.getrandbits(64),a) for _ in range(128)]
    data=pack(*(v for row in inp for v in row));want=pack(*(xor(*row) for row in inp))
    raw={str(mode):sample(path,pack(mode,len(inp))+data,want) for mode in range(4)}
    print("STC_S221_RAW",json.dumps({"n":str(n),"a":hex(a),"raw_ns":raw,"scope":"cold batch incl IO","count":len(inp)}),flush=True)
 elif lane=="hybrid":
  matrix=build("gf2_s216_matrix_replay");gen=build("gf2_s222_tables");engine=build("gf2_s222_hybrid_runtime")
  b=run(matrix,pack(0,0));assert b==matrix_reference();values=struct.unpack("<8192Q",b)
  # Independently reconstruct original S183 state and exponent tables from columns.
  def apply(cols,x):
   z=0
   while x:
    v=x&-x;z^=cols[v.bit_length()-1];x^=v
   return z
  state=[];exp=[]
  for d in (0,1):
   for k in range(64):
    cols=values[d*4096+k*64:d*4096+(k+1)*64]
    for j in range(16):
     for v in range(16):state.append(apply(cols,v<<(4*j)))
   for j in range(16):
    for digit in range(16):
     for k in range(64):
      x=1<<k
      for bit in range(4):
       if digit>>bit&1:
        start=d*4096+(j*4+bit)*64
        x=apply(values[start:start+64],x)
      exp.append(x)
  expected=[b,pack(*state),pack(*exp),map_reference(4,4)]
  tables=[b]
  for mode,spec in enumerate(((1,4,1),(4,0,0),(4,4,0)),1):
   data=run(gen,pack(*spec));assert data==expected[mode],(mode,len(data),len(expected[mode]));tables.append(data)
   print("STC_S222_TABLE",json.dumps({"mode":mode,"words":len(data)//8,"sha256":hashlib.sha256(data).hexdigest()}),flush=True)
  rng=random.Random(183);ns=(0,1,8,32,33,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])};rows.update((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096))
  rows=sorted(rows);assert len(rows)==5350
  frozen=json.loads((ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json").read_text())["rows"]
  assert len(frozen)==15
  for item in frozen:
   n,i,x=struct.unpack("<3Q",bytes.fromhex(item["input"]));assert oracle(pows,max(0,n-i),x)==int.from_bytes(bytes.fromhex(item["checksum"]),"little")
   rows.append((max(0,n-i),x))
  data=pack(*(v for row in rows for v in row));want=pack(*(oracle(pows,n,x) for n,x in rows))
  for mode in range(4):check(engine,pack(mode,256,32,len(rows))+tables[mode]+data,want)
  print("STC_S222_S183",json.dumps({"original_rows":5350,"frozen_rows":15,"oracle":len(rows)*4,"new_table_words":len(state)+len(exp),"dependency_table_words":len(b)//8+len(tables[3])//8}),flush=True)
  rng=random.Random(185);ns=tuple(range(65))+tuple(M-i for i in range(1,65))+(127,128,255,256,257,1024,32749,1<<20,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x123456789abcdef,M)
  rows={(n,x) for n in ns for x in (0,1,M,*[rng.getrandbits(64) for _ in range(8)])};rows.update((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096));rows=sorted(rows)
  data=pack(*(v for row in rows for v in row));want=pack(*(oracle(pows,n,x) for n,x in rows))
  cuts=((256,32),(4,2),(8,4),(16,8),(32,16))
  for c,b in cuts:check(engine,pack(3,c,b,len(rows))+tables[3]+data,want)
  print("STC_S222_S185",json.dumps({"original_rows":len(rows),"oracle":len(rows)*len(cuts),"cuts":cuts,"runtime_C":False,"runtime_Python":False}),flush=True)
  for n in (4,8,16,32,256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   xs=[rng.getrandbits(64) for _ in range(128)];data=pack(*(v for x in xs for v in (n,x)));want=pack(*(oracle(pows,n,x) for x in xs))
   raw={str(c):sample(engine,pack(3,c,b,len(xs))+tables[3]+data,want) for c,b in cuts}
   print("STC_S222_RAW",json.dumps({"n":str(n),"raw_ns":raw,"scope":"cold batch incl table load and IO; subset","count":len(xs)}),flush=True)
 else:raise AssertionError(lane)
