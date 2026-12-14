"""S243 pure STC nibble-matrix candidate and original S180 batch corpus.
No shared-library ABI or exact cold ELF layout acceptance."""
import json,random,statistics,struct,subprocess,time,sys,os
from test_stc_lea_muladd import ROOT,source,compile_stc,put,pack,parser,run
from replay_s233 import execute,M
from replay_s238 import sha,splice
from replay_s240 import cpu
from s206_gen import generate
def matrix(compiler,t,pows,oracle):
 paths={}
 for k,name in (("old","gf2_s216_matrix_replay.stc"),("new","gf2_s243_nibble.stc")):
  img=compile_stc(compiler,source(name));path=t/k;put(path,img);paths[k]=path
  print("STC_S243_PIN",json.dumps({"name":k,"bytes":len(img),"sha256":sha(img)}),flush=True)
 table=generate();assert sha(table)=="60e029e83025b5a8acb32ee45f5cef149971c8b9964a3f4b04f418f97fda9821"
 execute(paths["new"],pack(0,0),table)
 rng=random.Random(206)
 rows=[(n,i,x) for n in (0,1,8,16,17,255,256,257,32749,1<<40,1<<63,M-2,M-1,M) for i in (0,1,n,M) for x in (0,1,M,rng.getrandbits(64))]
 rows.extend(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(512))
 assert len(rows)==736
 frozen=json.loads((ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json").read_text())["rows"]
 for row in frozen:
  n,i,x=struct.unpack("<3Q",bytes.fromhex(row["input"]));assert pack(oracle(pows,max(0,n-i),x)).hex()==row["checksum"];rows.append((n,i,x))
 def payload(rows):return pack(*(v for row in rows for v in row))
 want=pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows))
 for mode in (1,2):execute(paths["new"],pack(mode,len(rows))+payload([(2,n,i,x) for n,i,x in rows]),want)
 rng=random.Random(207);maps=[];w=[]
 for d in (0,1):
  for k in range(64):
   for x in (0,M,*[1<<i for i in range(64)],*[rng.getrandbits(64) for _ in range(4)]):
    maps.append((0,d,k,x));w.append(oracle(pows,M-(1<<k) if d else 1<<k,x))
 for mode in (1,2):execute(paths["new"],pack(mode,len(maps))+payload(maps),pack(*w))
 negatives=0
 for data in (pack(3,0),pack(2,1,3,0,0,0),pack(2,1,0,2,0,0),pack(2,1,0,0,64,0)):
  q=subprocess.run([paths["new"]],input=data,capture_output=True,timeout=60)
  assert (q.returncode,q.stdout,q.stderr)==(65,b"",b"");negatives+=1
 print("STC_S243_MATRIX_ACCEPT",json.dumps({"cpu":cpu(),"s206_rows":736,"frozen_rows":len(frozen),"map_rows":len(maps),"oracle":2*(len(rows)+len(maps)),"table_words":8192,"negative":negatives,"runtime_C":False,"layout":"OPEN"}),flush=True)
 for count in (128,4096):
  for n in (256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   xs=[rng.getrandbits(64) for _ in range(count)];data=payload([(1,n,0,x) for x in xs]);want=pack(*(oracle(pows,n,x) for x in xs))
   specs={"old-scalar":(paths["old"],1),"new-scalar":(paths["new"],1),"new-window":(paths["new"],2)}
   raw={k:[] for k in specs}
   for j in range(9):
    order=list(specs);rng.shuffle(order)
    for k in order:
     path,mode=specs[k];start=time.perf_counter_ns();execute(path,pack(mode,count)+data,want);dt=time.perf_counter_ns()-start
     if j>=2:raw[k].append(dt)
   print("STC_S243_RAW",json.dumps({"cpu":cpu(),"n":str(n),"count":count,"scope":"cold batch including matrix initialization and IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
def batch(compiler,t):
 from replay_s233 import expected
 from replay_s242 import NAMES,words_for,sizes
 fam=("large22","largegold","largeneg","scheduled","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2")
 src=b"let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet count=input64\nlet z=0\nwhile 0<count\nset z=z^n\nset count=count-1\nend\nwrite64 z\nexit 0\n"
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);ops=list(zip(w[4::2],w[5::2]))
 hits=[i for i in range(len(ops)-2) if ops[i:i+3]==[(6,6),(6,0),(5,0)]]
 # Verify the actual parser opcode for XOR from source, not an assumed opcode.
 if not hits:
  hits=[i for i in range(len(ops)-3) if ops[i:i+2]==[(6,6),(6,0)] and ops[i+3]==(8,6)]
 assert len(hits)==1
 i=hits[0]+1;ir=splice(ir,i,i+1,[(6,0),(6,1),(6,2),(4,0),(6,3),(6,4),(4,0),(2,0),(6,2),(6,4),(2,0),(50,0)])
 st,img=run(compiler/"emitter",ir);assert st==0
 path=t/"batch";put(path,img)
 checks=0;raw_count=0
 for name in fam:
  idx=NAMES.index(name);rng=random.Random(35035+idx);tr,ho,fin=sizes(name)
  prior=[words_for(name,n,rng) for n in (*tr,*ho)];rows=[words_for(name,n,rng) for n in fin]
  assert len(rows)==6 and len({pack(*x) for x in prior+rows})==12
  for pos,row in enumerate(rows):
   n,a,b,c,d=row;want=expected([(n,(a*b+c*d)&M,(b+d)&M)])
   for count in (1,64,512):
    out=want if count&1 else pack(0)
    execute(path,pack(*row,count),out);checks+=1
    if pos not in (3,4,5):continue
    raw=[]
    for j in range(20):
     start=time.perf_counter_ns();execute(path,pack(*row,count),out);elapsed=time.perf_counter_ns()-start
     if j>=3:raw.append(elapsed)
    raw_count+=len(raw)
    print("STC_S243_BATCH_RAW",json.dumps({"family":name,"position":pos,"n":str(n),"batch":count,"input":pack(*row).hex(),"scope":"native STC cold process incl IO, no shared ABI equivalence","raw_ns":raw,"median_ns":statistics.median(raw)}),flush=True)
 print("STC_S243_BATCH_ACCEPT",json.dumps({"families":len(fam),"oracle":checks,"raw":raw_count,"elf_sha256":sha(img),"cpu":cpu(),"shared_abi":"OPEN","runtime_C":False}),flush=True)
def run_lane(lane,compiler,t,pows,oracle):
 if lane=="matrix":matrix(compiler,t,pows,oracle)
 elif lane=="batch":batch(compiler,t)
 else:raise AssertionError(lane)
