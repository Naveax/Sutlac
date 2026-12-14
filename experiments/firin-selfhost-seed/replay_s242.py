"""S242: missing V110 classical body coverage, 121 families in seven independent shards.
This is the pinned S171 baseline, not a claim that the newest experiment wins every family.
Exact original fixtures, final positions, rival sources and 101 retained measurements."""
import json,math,os,random,statistics,struct,subprocess,sys,traceback
from test_stc_lea_muladd import ROOT,pack,parser,run,put
from replay_s238 import sha
FROZEN=ROOT.parent/"firin-native-v110"
sys.path.insert(0,str(FROZEN))
from fixtures import NAMES,fixture,words_for,sizes
SKIP={"large22","largegold","largeneg","scheduled","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2"}
RIVALS=("gcc","clang","g++","clang++","rustc")
def split(raw):
 w=struct.unpack("<"+"Q"*(len(raw)//8),raw);na=w[0];pos=na+2;nf=w[na+1];base=0
 for f in range(nf+1):
  argc,count=w[pos:pos+2];end=pos+2+2*count
  assert end<=len(w)
  if f==nf:
   assert argc==0 and end==len(w)
   return w[:pos],base,list(zip(w[pos+2:end:2],w[pos+3:end:2]))
  base+=count;pos=end
 raise AssertionError("missing main")
def clock_ir(raw):
 prefix,base,ops=split(raw)
 assert ops[-3:]==[(9,0),(1,0),(10,0)] and sum(op==9 for op,_ in ops)==1
 reads=[j for j,(op,arg) in enumerate(ops) if op==11]
 assert reads and all(ops[j+1][0] in (7,8) for j in reads)
 begin=reads[-1]+2;stop=len(ops)-3
 assert begin<stop and all(op not in (9,15,16) for op,arg in ops[:begin])
 assert all(op!=11 for op,arg in ops[begin:])
 new=[]
 for j,(op,arg) in enumerate(ops):
  if j==begin:new.append((41,0))
  if j==stop:new.append((42,0))
  if op in (15,16):
   assert begin<=arg-base<=stop,(j,arg,base,begin,stop)
   arg+=1
  new.append((op,arg))
  if j==stop:new.extend(((43,0),(9,0)))
 return pack(*prefix,0,len(new),*(v for pair in new for v in pair)),len(reads),begin-2*len(reads)
def call(path,data,timed):
 q=subprocess.run([path],input=data,capture_output=True,timeout=30)
 assert q.returncode==0 and not q.stderr and len(q.stdout)==(16 if timed else 8),(str(path),q.returncode,q.stderr[:200],len(q.stdout))
 if timed:
  elapsed=struct.unpack_from("<Q",q.stdout,8)[0];assert 0<elapsed<30_000_000_000
  return q.stdout[:8],elapsed
 return q.stdout
def stats(a):
 s=sorted(a);m=statistics.median(s)
 return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(x-m) for x in s)}
def run_lane(lane,compiler,t,pows,oracle):
 assert lane=="classic-body"
 shard=int(os.environ["SHARD"]);assert 0<=shard<7
 families=[(i,n) for i,n in enumerate(NAMES) if n not in SKIP]
 assert len(NAMES)==130 and len(families)==121 and len(set(NAMES))==130
 todo=[pair for i,pair in enumerate(families) if i%7==shard]
 timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 cpu=next((l.split(":",1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")),"unknown")
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 print("STC_S242_PROVENANCE",json.dumps({"shard":shard,"shards":7,"families":len(todo),"cpu":cpu,"fixture_sha256":sha((FROZEN/"fixtures.py").read_bytes()),"reference_c_sha256":sha((FROZEN/"reference.c").read_bytes()),"reference_rs_sha256":sha((FROZEN/"reference.rs").read_bytes()),"ordinary_emitter_sha256":sha((compiler/"emitter").read_bytes()),"clock_emitter_sha256":sha(timer.read_bytes()),"rival_versions":{k:subprocess.check_output([k,"--version"],text=True).splitlines()[0] for k in RIVALS},"scope":"S171 baseline raw clock, frozen original classical body; nine previously measured XOR families excluded","production":False}),flush=True)
 accepted=checks=profiles=raw_count=0;blocked=[]
 for idx,name in todo:
  try:
   work=t/("family-"+str(idx));work.mkdir()
   st,ir=parser(compiler,fixture(name).encode());assert st==0
   st,plain=run(compiler/"emitter",ir);assert st==0
   assert run(timer,ir)==(0,plain),"ordinary clock emitter mismatch"
   body_ir,inputs,preinit=clock_ir(ir)
   st,body=run(timer,body_ir);assert st==0 and body.count(bytes.fromhex("b8e4000000bf04000000"))==2
   ordinary=work/"ordinary";put(ordinary,plain)
   paths={"stc":work/"stc"};put(paths["stc"],body)
   meta={}
   for k in RIVALS:
    exe=work/k
    if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
    else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
    subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
    meta[k]={"argv":cmd,"sha256":sha(exe.read_bytes())}
   print("STC_S242_FAMILY",json.dumps({"index":idx,"name":name,"inputs":inputs,"pre_read_declaration_ops":preinit,"ordinary_sha256":sha(plain),"clock_sha256":sha(body),"rivals":meta}),flush=True)
   rng=random.Random(35035+idx);tr,ho,fin=sizes(name)
   prior=[words_for(name,n,rng) for n in (*tr,*ho)];final=[words_for(name,n,rng) for n in fin]
   assert len(final)==6 and len({pack(*x) for x in prior+final})==12
   results=[]
   for words in final:
    assert len(words)==inputs,(name,len(words),inputs)
    data=pack(*words);want,_=call(paths["gcc"],data,True)
    assert call(ordinary,data,False)==want
    for k,path in paths.items():
     got,_=call(path,data,True);assert got==want,(name,k,words,got.hex(),want.hex())
    checks+=1+len(paths);results.append(want)
   for position in ((4,) if name=="empty" else (4,3,5)):
    data=pack(*final[position]);want=results[position];raw={k:[] for k in paths}
    for j in range(106):
     order=list(paths);rng.shuffle(order)
     for k in order:
      got,elapsed=call(paths[k],data,True);assert got==want,(name,k,position)
      if j>=5:raw[k].append(elapsed)
    result={k:stats(v) for k,v in raw.items()}
    fast=min(RIVALS,key=lambda k:result[k]["median_ns"]);a=result["stc"]["median_ns"];b=result[fast]["median_ns"]
    print("STC_S242_SCORE",json.dumps({"index":idx,"name":name,"n":str(final[position][0]),"position":position,"input":data.hex(),"checksum":want.hex(),"cpu":cpu,"body":result,"body_goal":{"fastest":fast,"stc_ns":a,"rival_ns":b,"speedup":b/a,"fivefold":5*a<=b},"pre_read_declaration_ops":preinit,"production":False}),flush=True)
    profiles+=1;raw_count+=sum(len(v) for v in raw.values())
   accepted+=1
  except Exception as exc:
   blocked.append({"index":idx,"name":name,"error":repr(exc)})
   print("STC_S242_BLOCKED",json.dumps(blocked[-1]),flush=True)
   traceback.print_exc()
 print("STC_S242_ACCEPT",json.dumps({"shard":shard,"cpu":cpu,"accepted_families":accepted,"expected_families":len(todo),"blocked":blocked,"oracle":checks,"profiles":profiles,"raw":raw_count,"production":False}),flush=True)
 assert not blocked
