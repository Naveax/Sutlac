"""S236 guarded radix-4/radix-8 division; independent bigint and historical XOR oracle."""
import hashlib,json,random,statistics,subprocess,time
from test_stc_lea_muladd import compile_stc,source,put,pack
from replay_s233 import bounded,wide,payload,expected,execute,M
def sha(b):return hashlib.sha256(b).hexdigest()
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane=="radix"
 names={"s235":"xor_s235_prefix.stc","r4":"xor_s236_radix4.stc","r8":"xor_s236_radix8.stc","r16":"xor_s237_radix16.stc","div":"div_s236_radix.stc"}
 paths={}
 for k,name in names.items():
  b=compile_stc(compiler,source(name));path=t/k;put(path,b);paths[k]=path
  print("STC_S237_ELF",json.dumps({"name":k,"bytes":len(b),"sha256":sha(b)}),flush=True)
 assert sha(paths["s235"].read_bytes())=="bfbf0dbbdb859b06d38c726d4822558d8fa284783899c8f3a0f7e7f8f2eb6787"
 rng=random.Random(236)
 divrows=[]
 for k in range(64):
  for m in {max(1,(1<<k)-1),1<<k,min(M,(1<<k)+1)}:
   for h in {0,m-1,m//2}:
    for l in (0,1,M,1<<63):divrows.append((h,l,m))
 divrows.extend((h,l,m) for m,h,l in ((rng.randrange(1,M+1),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)) if h<m)
 divrows.extend([(M-1,M,M),(1<<63,0,M),(1<<63,M,(1<<63)+1)])
 divrows=sorted(set(divrows))
 want=pack(*(v for h,l,m in divrows for v in divmod((h<<64)+l,m)))
 for mode in (2,3,4):
  proc=subprocess.run([paths["div"]],input=pack(mode)+payload(divrows),capture_output=True,timeout=300)
  assert proc.returncode==0 and not proc.stderr and len(proc.stdout)==len(want),(mode,proc.returncode,len(proc.stdout),len(want))
  for i,row in enumerate(divrows):
   got=proc.stdout[16*i:16*i+16];expected_pair=want[16*i:16*i+16]
   assert got==expected_pair,(mode,i,row,got.hex(),expected_pair.hex())
  print("STC_S237_DIV_ACCEPT",json.dumps({"mode":mode,"rows":len(divrows),"outputs":2*len(divrows)}),flush=True)
 negatives=0
 for mode,row in ((2,(0,0,0)),(3,(1,0,1)),(5,(0,0,1)),(1,(0,0,1))):
  q=subprocess.run([paths["div"]],input=pack(mode)+payload([row]),capture_output=True,timeout=12)
  assert q.returncode==65 and not q.stdout and not q.stderr;negatives+=1
 a,b=bounded(),wide()
 # Dense, wide and boundary corpus; exact original S174 rows unchanged.
 extra=sorted({(n,x,s&M) for n in (0,1,2,3,127,256,32749,1<<32,1<<63,M)
 for s in (0,1,M,2,22,1<<32,(1<<61)-1,1<<61,(1<<61)+1,(1<<62)-1,1<<62,(1<<62)+1,1<<63,0x9e3779b97f4a7c15)
 for x in (0,1,M,1<<63,rng.getrandbits(64))}|{tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(1024)})
 # Keep all six original control/optimized modes for both candidates.
 for rows in (a,b,extra):
  data=payload(rows);want=expected(rows)
  for k in ("r4","r8","r16"):
   for mode in range(6):execute(paths[k],pack(mode)+data,want)
 print("STC_S237_ACCEPT",json.dumps({"division_rows":len(divrows),"division_outputs":6*len(divrows),"division_negative":negatives,"xor_rows":len(a)+len(b)+len(extra),"unique_xor":len(set(a+b+extra)),"xor_oracle":18*(len(a)+len(b)+len(extra)),"runtime_C":False}),flush=True)
 for n in (2,127,256,32749,1<<40,M):
  for stride in (0,1,M,1<<37,22,(1<<62)-1,0x9e3779b97f4a7c15,0xaaaaaaaaaaaaaaaa):
   rows=[(n,rng.getrandbits(64),stride) for _ in range(256)]
   data=pack(1)+payload(rows);want=expected(rows);raw={k:[] for k in ("s235","r4","r8","r16")}
   for round in range(9):
    order=list(raw);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();execute(paths[k],data,want);elapsed=time.perf_counter_ns()-start
     if round>=2:raw[k].append(elapsed)
   med={k:statistics.median(v) for k,v in raw.items()}
   print("STC_S237_RAW",json.dumps({"n":str(n),"stride":hex(stride),"count":256,"scope":"cold batch including IO","raw_ns":raw,"median_ns":med,"speedup":{k:med["s235"]/med[k] for k in ("r4","r8","r16")}}),flush=True)
