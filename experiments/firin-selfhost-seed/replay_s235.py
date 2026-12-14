"""S235: staged power-of-two normalization, independent S174 oracle and paired cold timing."""
import hashlib,json,random,statistics,subprocess,time
from test_stc_lea_muladd import compile_stc,source,put,pack
from replay_s233 import bounded,wide,payload,expected,execute,M
def sha(b):return hashlib.sha256(b).hexdigest()
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane=="staged"
 old=compile_stc(compiler,source("xor_s233_prefix.stc"))
 new=compile_stc(compiler,source("xor_s235_prefix.stc"))
 paths={"s234":t/"s234-prefix","s235":t/"s235-prefix"}
 for k,b in (("s234",old),("s235",new)):
  put(paths[k],b)
  print("STC_S235_ELF",json.dumps({"name":k,"bytes":len(b),"sha256":sha(b)}),flush=True)
 a,b=bounded(),wide()
 # Extra exact admission boundaries, including INT64_MIN, wraparound, adjacent nonpowers.
 extra=sorted({(n,x,s&M) for k in range(64)
  for s in (1<<k,-(1<<k),(1<<k)-1,(1<<k)+1)
  for n in (0,1,2,3,127,256,32749,M)
  for x in (0,1,M,0x8000000000000000)})
 for rows in (a,b,extra):
  data=payload(rows);want=expected(rows)
  for mode in range(6):execute(paths["s235"],pack(mode)+data,want)
 q=subprocess.run([paths["s235"]],input=pack(6,0),capture_output=True,timeout=12)
 assert q.returncode==65 and not q.stdout and not q.stderr
 print("STC_S235_ACCEPT",json.dumps({"bounded":len(a),"wide":len(b),"extra":len(extra),"unique_inputs":len(set(a+b+extra)),"oracle":6*(len(a)+len(b)+len(extra)),"negative":1,"runtime_C":False}),flush=True)
 rng=random.Random(235)
 for n in (2,127,256,32749,1<<40,M):
  for stride in (0,1,M,1<<1,1<<16,1<<37,1<<63,(-(1<<37))&M,22,0x9e3779b97f4a7c15):
   rows=[(n,rng.getrandbits(64),stride) for _ in range(256)]
   data=pack(1)+payload(rows);want=expected(rows);raw={k:[] for k in paths}
   for round in range(11):
    order=list(paths);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();execute(paths[k],data,want);elapsed=time.perf_counter_ns()-start
     if round>=2:raw[k].append(elapsed)
   med={k:statistics.median(v) for k,v in raw.items()}
   print("STC_S235_RAW",json.dumps({"n":str(n),"stride":hex(stride),"count":256,"mode":1,"scope":"cold batch including IO","raw_ns":raw,"median_ns":med,"speedup":med["s234"]/med["s235"]}),flush=True)
