"""S247: V124 exact live-state corpus and opt-in native pipeline.
Python only builds test fixtures and independent oracles; target executables and passes are STC."""
import json,os,random,struct,subprocess,shutil,time
from test_stc_lea_muladd import source,put,pack,parser,run,compile_stc,ROOT
from replay_s238 import sha,gitblob
from replay_s246_generic import loop,suffix,model,make,words,parse
from replay_s240 import cpu
M=(1<<64)-1
MS=(3,5,6,7,9,10)
ORIG="let n=input64\nlet a=input64\nlet m=input64\nlet i=input64\nlet t=input64\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nwrite64 i\nwrite64 a\nwrite64 m\nwrite64 n\nexit 0\n"
def step(t,a,i,m):return (((t^a)+i)&M)%m
def direct(n,a,m,i,t):
 if i<n and m==0:return (75,b"")
 while i<n:t=step(t,a,i,m);i+=1
 return 0,pack(t,i,a,m,n)
def large(n,a,m,i,t):
 if i>=n or not m:return direct(n,a,m,i,t)
 t=step(t,a,i,m);i+=1
 count=(n-i)//m;mapping=[]
 for j in range(m):
  x=j
  for k in range(m):x=step(x,a,i+k,m)
  mapping.append(x)
 q=count
 while q:
  if q&1:t=mapping[t]
  q>>=1
  if q:mapping=[mapping[x] for x in mapping]
 i+=count*m
 return direct(n,a,m,i,t)
def invoke(path,w):
 q=subprocess.run([path],input=pack(*w),capture_output=True,timeout=15)
 assert not q.stderr
 return q.returncode,q.stdout
def cycle(c,t,lane):
 original=(ROOT.parent/"firin-native-v118"/"test_mod_cycle_v124.py").read_bytes()
 assert gitblob(original)=="6131f8c7529926b3bd45de888f9b0dedd5b72290"
 src=source("mod_s247_cycle.stc");rng=random.Random(124124)
 runtime=[];wide=[];const={m:[] for m in MS};constwide={m:[] for m in MS}
 # Preserve original generation order and RNG consumption, including other lanes.
 for m in (0,1,2,3,5,6,7,8,9,10,11,17,257,65537,1<<63,M):
  for trips in (0,1,255,256,257,511,1024):
   for j in range(8):
    i=rng.getrandbits(64) if j%2 else rng.randrange(65536)
    n=min(M,i+trips);a=rng.getrandbits(63 if j%2==0 else 64);v=rng.getrandbits(64)
    runtime.append((n,a,m,i,v))
 for m in MS:
  for j in range(32):
   a=rng.getrandbits(60);n=M-a-15-rng.randrange(65536);i=rng.randrange(65536);v=rng.getrandbits(64)
   wide.append((n,a,m,i,v))
 for m in MS:
  for trips in (0,1,255,256,257,1024):
   for j in range(16):
    i=rng.getrandbits(64) if j%2 else rng.randrange(65536)
    n=min(M,i+trips);a=rng.getrandbits(63 if j%2==0 else 64);v=rng.getrandbits(64)
    const[m].append((n,a,m,i,v))
  for j in range(32):
   a=rng.getrandbits(60);n=M-a-15-rng.randrange(65536);i=rng.randrange(65536);v=rng.getrandbits(64)
   constwide[m].append((n,a,m,i,v))
 if lane.startswith("const-"):
  m=int(lane[6:]);assert m in MS
  src=src.replace(b"let d=m\n",f"let d={m}\n".encode());old=ORIG.replace("%m",f"%{m}")
  cases=const[m];big=constwide[m]
 else:
  assert lane in ("runtime-a","runtime-b")
  half=int(lane=="runtime-b");old=ORIG
  cases=runtime[half::2];big=wide[half::2]
 paths={}
 for k,s in (("base",old.encode()),("cycle",src)):
  img=compile_stc(c,s);path=t/k;put(path,img);paths[k]=path
  print("STC_S247_PIN",json.dumps({"lane":lane,"name":k,"elf_sha256":sha(img),"bytes":len(img)}),flush=True)
 checks=0
 for w in cases:
  want=direct(*w)
  for path in paths.values():assert invoke(path,w)==want,(lane,w,invoke(path,w),want);checks+=1
 for w in big:
  assert invoke(paths["cycle"],w)==large(*w),(lane,w);checks+=1
 # New boundaries: force fallback around wrapping, zero modulus, and arbitrary live state.
 rng=random.Random(247)
 extra=[]
 for m in ((int(lane[6:]),) if lane.startswith("const-") else (0,1,2,3,5,6,7,8,9,10,11,257,65537,1<<63,M)):
  for a in (0,1,M,M-1,M-15,1<<63,rng.getrandbits(64)):
   for start in (0,127,M-257,M-1):
    n=min(M,start+257);v=rng.getrandbits(64);extra.append((n,a,m,start,v))
 for w in extra:
  want=direct(*w)
  for path in paths.values():assert invoke(path,w)==want,(lane,w);checks+=1
 # Timing only paired native executables on identical inputs; no rival promotion.
 import statistics
 raw_count=0
 for m in ((int(lane[6:]),) if lane.startswith("const-") else MS):
  for n in (127,32749):
   w=(n,0x123456789abcdef,m,0,7);want=direct(*w);raw={k:[] for k in paths}
   for j in range(13):
    order=list(paths);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();assert invoke(paths[k],w)==want;elapsed=time.perf_counter_ns()-start
     if j>=2:raw[k].append(elapsed)
   med={k:statistics.median(v) for k,v in raw.items()};raw_count+=22
   print("STC_S247_RAW",json.dumps({"lane":lane,"cpu":cpu(),"m":m,"n":n,"scope":"cold process including IO","raw_ns":raw,"median_ns":med,"speedup":med["base"]/med["cycle"]}),flush=True)
 print("STC_S247_ACCEPT",json.dumps({"lane":lane,"historical_bounded":len(cases),"historical_wide":len(big),"extra":len(extra),"oracle":checks,"raw":raw_count,"runtime_C":False,"default_pipeline":"OPEN"}),flush=True)
def build_even(c,t):
 marker=0x246123456789abc2;capmark=0x246123456789abd0
 a=words(parse(c,loop(marker)));b=words(parse(c,loop(marker,capmark)))
 assert a.count(marker)==b.count(marker)==1 and b.count(capmark)==2
 pm=a.index(marker);rm=b.index(marker);cp=b.index(capmark);cq=b.index(capmark,cp+1)
 assert a[pm-1]==1 and all(b[i-1]==1 for i in (rm,cp,cq))
 src=source("rewrite_s246_even_template.stc")
 for key,v in (("pn",len(a)),("rn",len(b)),("pm",pm),("rm",rm),("cp",cp),("cq",cq)):
  old=f"let {key}=0\n".encode();assert src.count(old)==1;src=src.replace(old,f"let {key}={v}\n".encode())
 for key,values in (("pat",a),("repl",b)):
  old=f"set {key}[0]=0\n".encode();assert src.count(old)==1
  src=src.replace(old,"".join(f"set {key}[{i}]={v}\n" for i,v in enumerate(values)).encode())
 return make(c,t,"even",src)
def pipeline(c,t):
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"))
 build_even(c,bundle)
 names=("lexer","parser","straight","even","emitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 driver=ROOT/"sutlac-opt-s247.sh";src=t/"program with spaces.stc";out=t/"native output"
 def cmd(path=out,digest=pin):return ["/bin/bash",driver,bundle,src,path,digest]
 def compile_status(status=0,path=out,digest=pin):
  q=subprocess.run(cmd(path,digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and path.stat().st_mode&0o777==0o700
  return q
 checks=rewrites=unchanged=negatives=0;rng=random.Random(247)
 cases=[]
 for m in (0,2,6,14,22,74,1<<63,M-1):
  rows=[((n,rng.getrandbits(64)),None) for n in (0,1,64,127,32749,1<<63,M)]
  cases.append((loop(m).encode(),[(pack(n,a),pack(model(n,a,m))) for (n,a),_ in rows],True))
 for _ in range(12):
  a,b=rng.getrandbits(64),rng.getrandbits(64)
  text=f"let x=input64\nlet a={a}\nlet b={b}\nlet z=a*b\nwrite64 (x+0)^z\nexit 0\n".encode()
  cases.append((text,[(pack(x),pack(x^((a*b)&M))) for x in (0,M,rng.getrandbits(64))],True))
 for m in (1,3,45):
  cases.append((loop(m).encode(),[(pack(0,7),pack(7))],False))
 cases.append((b"let x=input64\nwrite64 x%0\nexit 0\n",[],False))
 cases.append((b"array a[16]\nlet x=input64\nset a[0]=x\nwrite64 a[0]\nexit 0\n",[(pack(7),pack(7))],False))
 for text,rows,changed in cases:
  src.write_bytes(text);out.unlink(missing_ok=True)
  compile_status()
  st,ir=parser(c,text);assert st==0
  st,plain=run(c/"emitter",ir);assert st==0
  assert (out.read_bytes()!=plain)==changed
  if changed:rewrites+=1
  else:unchanged+=1
  for inp,want in rows:assert run(out,inp)==(0,want);checks+=1
  if b"%0" in text:assert run(out,pack(7))==(75,b"");checks+=1
 out.unlink(missing_ok=True);src.write_bytes(b"let x=bad\nexit 0\n")
 compile_status(65);assert not out.exists();negatives+=1
 src.write_bytes(b"exit 0\n");compile_status(65,digest="0"*64);assert not out.exists();negatives+=1
 old=(bundle/"straight").read_bytes();(bundle/"straight").write_bytes(old+b"x")
 compile_status(65);assert not out.exists();negatives+=1
 (bundle/"straight").write_bytes(old)
 out.write_bytes(b"preserve");compile_status(73);assert out.read_bytes()==b"preserve";out.unlink();negatives+=1
 a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 a.communicate(timeout=120);b.communicate(timeout=120)
 assert sorted([a.returncode,b.returncode])==[0,73];assert run(out,b"")== (0,b"")
 assert not list(t.glob(".sutlac-bootstrap.*"));negatives+=1
 print("STC_S247_PIPELINE_ACCEPT",json.dumps({"cpu":cpu(),"rewritten_programs":rewrites,"byte_equal_fallback":unchanged,"oracle":checks,"negative_and_race":negatives,"manifest_sha256":pin,"python_at_compile_time":False,"default_pipeline":"OPEN","single_executable_driver":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pipeline":pipeline(c,t)
 else:cycle(c,t,lane)
