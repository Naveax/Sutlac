"""S184 cyclic basis construction and scalar native replay, C-free candidate."""
import os,struct,random,json,time,subprocess,hashlib
from test_stc_lea_muladd import compile_stc,source,put,pack,ROOT
from s206_gen import generate as matrix_reference
from s200_gen import generate as map_reference
M=(1<<64)-1
def run_lane(lane,compiler,t,pows,oracle):
 assert lane=="poly"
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
 path=build("gf2_s223_cyclic_poly")
 generated=run(path,pack(0,0));words=struct.unpack("<1154Q",generated)
 p,mu=words[:2];basis=words[2:66];inverse=words[66:130];to=words[130:386];from_=words[386:642];coeff=words[642:]
 assert p==0x13ed4a358913201 and mu==0x13fd0cd417496dc
 def apply(m,x):
  z=0
  while x:
   v=x&-x;z^=m[v.bit_length()-1];x^=v
  return z
 def pmul(a,b):
  z=0
  while b:
   v=b&-b;z^=a<<(v.bit_length()-1);b^=v
  while z.bit_length()>64:z^=((1<<64)|p)<<(z.bit_length()-65)
  return z
 assert tuple(oracle(pows,k,1) for k in range(64))==basis
 assert apply(basis,p)==oracle(pows,64,1)
 for k in range(64):assert apply(basis,inverse[k])==1<<k
 rem=1<<128;quot=0
 while rem.bit_length()>64:
  j=rem.bit_length()-65;quot^=1<<j;rem^=((1<<64)|p)<<j
 assert quot==(1<<64)|mu
 for pos in range(16):
  for digit in range(16):
   assert to[pos*16+digit]==apply(inverse,digit<<(4*pos))
   assert from_[pos*16+digit]==apply(basis,digit<<(4*pos))
 for d in (0,1):
  for k in range(16):
   for digit in range(16):
    n=digit<<(4*k)
    if d:n=M-n
    assert apply(basis,coeff[d*256+k*16+digit])==oracle(pows,n,1)
 print("STC_S223_BASIS",json.dumps({"mod":hex(p),"mu":hex(mu),"words":len(words),"sha256":hashlib.sha256(generated).hexdigest()}),flush=True)
 r=random.Random(184);pairs=[(r.getrandbits(64),r.getrandbits(64)) for _ in range(16384)]
 check(path,pack(2,len(pairs),*(v for row in pairs for v in row)),pack(*(pmul(a,b) for a,b in pairs)))
 ns=(0,1,8,32,33,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
 rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])};rows.update((r.getrandbits(64),r.getrandbits(64)) for _ in range(4096));rows=sorted(rows)
 data=pack(*(v for row in rows for v in row));want=pack(*(oracle(pows,n,x) for n,x in rows))
 check(path,pack(1,len(rows))+data,want)
 # Replay the two original independent matrix/combination controls on S184's corpus.
 matrix=build("gf2_s216_matrix_replay");gen=build("gf2_s222_tables");engine=build("gf2_s222_hybrid_runtime")
 basis_table=run(matrix,pack(0,0));assert basis_table==matrix_reference()
 combo_table=run(gen,pack(4,4,0));assert combo_table==map_reference(4,4)
 for mode,tab in ((0,basis_table),(3,combo_table)):
  check(engine,pack(mode,256,32,len(rows))+tab+data,want)
 print("STC_S223_ACCEPT",json.dumps({"original_rows":len(rows),"scalar_oracle":len(rows),"control_oracle":2*len(rows),"mul_oracle":len(pairs),"generated_words":len(words),"hardware_pclmul":"OPEN","runtime_C":False,"runtime_Python":False}),flush=True)
 for n in ns:
  xs=[r.getrandbits(64) for _ in range(128)];data=pack(*(v for x in xs for v in (n,x)));want=pack(*(oracle(pows,n,x) for x in xs))
  raw={"poly":sample(path,pack(1,len(xs))+data,want),"basis":sample(engine,pack(0,256,32,len(xs))+basis_table+data,want),"combo":sample(engine,pack(3,256,32,len(xs))+combo_table+data,want)}
  print("STC_S223_RAW",json.dumps({"n":str(n),"raw_ns":raw,"scope":"cold batch incl init/table load and IO; not warm C comparison","count":len(xs)}),flush=True)
