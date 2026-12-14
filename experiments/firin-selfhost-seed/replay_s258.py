"""S258: isolated native GF2 routing, standalone register/stack ABI,
and pure STC on-demand matrix generation. C/assembly harness is test-only."""
import json,random,struct,subprocess,time,statistics,shutil,os
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run,compile_stc
from replay_s238 import sha,splice
from replay_s233 import execute,M
from replay_s246_generic import words,parse,make
from replay_s240 import emit_block,cpu
from replay_s256 import block_for
from replay_s247 import build_even
from replay_s250 import build_ssa
MARK=1680565633210657511
def build_rule(c,t):
 from test_v108 import source as orig_source
 from replay_s246_generic import parse,make,passbytes
 rng=random.Random(108108)
 patterns=[];replacements=[]
 for multi in (False,True):
  orig=orig_source(multi).encode();ir=parse(c,orig);patterns.append(words(ir))
  # Replacement has no user-facing intrinsic; OP50 is generated only for the exact admitted IR.
  candidate=b"let n=input64\nlet i=input64\nlet x=input64\nset x=1680565633210657511\n"
  if multi:candidate+=b"if i<n\nset i=n\nend\n"
  candidate+=b"write64 x\n"
  if multi:candidate+=b"write64 i\n"
  candidate+=b"exit 0\n"
  raw=parse(c,candidate);w=words(raw);ops=list(zip(w[4::2],w[5::2]))
  hits=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,MARK),(8,2)]]
  assert len(hits)==1
  replacements.append(words(splice(raw,hits[0],hits[0]+2,[(6,0),(6,1),(6,2),(50,0),(8,2)])))
 src=source("rewrite_s257_gf2.stc")
 for name,values in zip(("p0","p1","r0","r1"),patterns+replacements):
  assert len(values)<=128
  key=("pn" if name[0]=="p" else "rn")+name[1]
  needle=f"let {key}=0\n".encode();assert src.count(needle)==1
  src=src.replace(needle,f"let {key}={len(values)}\n".encode())
  needle=f"set {name}[0]=0\n".encode();assert src.count(needle)==1
  src=src.replace(needle,"".join(f"set {name}[{i}]={v}\n" for i,v in enumerate(values)).encode())
 opt=make(c,t,"gf2",src)
 assert sha(opt.read_bytes())=="3c10fa563b7f2ac1a8dfac288d4d31b92d50dc01a49442861e8d2928b67557bc"
 return opt

def pipeline(c,t,pows,oracle):
 from test_v108 import source as gfsource
 from replay_s246_generic import loop,model
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 build_rule(c,bundle)
 block=block_for(t,0,1);em=emit_block(c,t,"gf2",block);shutil.copy2(em,bundle/"gf2emitter")
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"));build_even(c,bundle);build_ssa(c,bundle)
 names=("lexer","parser","gf2","ssa","straight","even","emitter","gf2emitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 src=t/"source with spaces.stc";out=t/"native output";drv=ROOT/"sutlac-opt-s258.sh"
 def cmd(digest=pin):return ["/bin/bash",drv,bundle,src,out,digest]
 def comp(status=0,digest=pin):
  q=subprocess.run(cmd(digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and out.stat().st_mode&0o777==0o700
 rng=random.Random(258);checks=0;admitted=0;fallback=0
 for multi in (False,True):
  text=gfsource(multi);variants=(text,text.replace("let n=","let limit=").replace("i<n","i<limit"))
  for text in variants:
   src.write_text(text);out.unlink(missing_ok=True);comp()
   assert out.read_bytes().count(block)==1;admitted+=1
   for n in (0,1,16,17,257,32749,1<<63,M-33,M):
    for i in (0,n,M):
     x=rng.getrandbits(64);want=pack(oracle(pows,max(0,n-i),x))
     if multi:want+=pack(max(n,i))
     execute(out,pack(n,i,x),want);checks+=1
 for text in (gfsource(False).replace("13)","12)"),gfsource(True).replace("i+1","i+2"),"let x=input64\nwrite64 x\nexit 0\n"):
  src.write_text(text);out.unlink();comp()
  assert block not in out.read_bytes();fallback+=1
  st,ir=parser(c,text.encode());assert st==0;st,img=run(c/"emitter",ir);assert st==0
  assert out.read_bytes()==img
  if "while" in text:
   data=pack(7,0,123);control=t/"control";put(control,img);assert run(out,data)==run(control,data);checks+=1
  else:assert run(out,pack(123))==(0,pack(123));checks+=1
 src.write_text(loop(38));out.unlink();comp()
 assert block not in out.read_bytes() and run(out,pack(M,17))==(0,pack(model(M,17,38)));checks+=1
 # Explicit namespace isolation, component tamper, missing component, output collision and race.
 out.unlink();src.write_text(gfsource(False));comp(65,"0"*64);assert not out.exists()
 for name in ("gf2","gf2emitter"):
  path=bundle/name;before=path.read_bytes();path.write_bytes(before+b"x");comp(65);assert not out.exists();path.write_bytes(before)
 path=bundle/"gf2emitter";path.rename(bundle/"missing");comp(66);assert not out.exists();(bundle/"missing").rename(path)
 out.write_bytes(b"keep");comp(73);assert out.read_bytes()==b"keep";out.unlink()
 a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 a.communicate(timeout=120);b.communicate(timeout=120)
 assert sorted([a.returncode,b.returncode])==[0,73] and out.read_bytes().count(block)==1
 assert not list(t.glob(".sutlac-bootstrap.*"))
 print("STC_S258_ACCEPT",json.dumps({"lane":"pipeline","cpu":cpu(),"oracle":checks,"admitted":admitted,"fallback":fallback,"negative_and_race":6,"manifest_sha256":pin,"python_at_compile_time":False,"default_pipeline":"OPEN"}),flush=True)
def abi(c,t,pows,oracle):
 rng=random.Random(258);rows=[]
 for n in (0,1,8,16,17,255,256,257,32749,1<<63,M-33,M-2,M-1,M):
  for i in (0,1,n,M):
   for x in (0,1,M,rng.getrandbits(64)):rows.append((n,i,x))
 rows.extend(tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(2048))
 rows.extend((rng.getrandbits(64),0,rng.getrandbits(64)) for _ in range(2048))
 data=pack(*(v for row in rows for v in row))
 want=pack(*(v for n,i,x in rows for v in (oracle(pows,max(0,n-i),x),0)))
 for fast,mul in ((0,1),(1,0)):
  block=block_for(t,fast,mul);(t/"opcode.bin").write_bytes(block)
  exe=t/f"abi-{fast}-{mul}"
  subprocess.run([os.environ["CC"],"-O2","-std=c17","-Wall","-Wextra","-Werror",str(ROOT/"s258_abi_driver.c"),str(ROOT/"s258_abi.S"),"-o",str(exe)],cwd=t,check=True)
  execute(exe,data,want)
  assert run(exe,b"x")== (65,b"")
 print("STC_S258_ACCEPT",json.dumps({"lane":"abi","cpu":cpu(),"oracle":4*len(rows),"rows":len(rows),"variants":2,"negative":2,"canary_mask":2047,"scope":"standalone exact opcode GPR/stack; flags and vector state not promised","runtime_C":"test harness only"}),flush=True)
def lazy(c,t,pows,oracle,policy):
 rng=random.Random(258);src=source("gf2_s258_lazy.stc")
 assert src.count(b"let policy=1\n")==1
 src=src.replace(b"let policy=1\n",f"let policy={policy}\n".encode())
 paths={}
 for k,raw in (("eager",source("gf2_s243_nibble.stc")),("lazy",src)):
  path=t/k;put(path,compile_stc(c,raw));paths[k]=path
 rows=[(2,n,i,x) for n in (0,1,8,16,17,255,256,257,32749,1<<40,1<<63,M-2,M-1,M) for i in (0,1,n,M) for x in (0,1,M,rng.getrandbits(64))]
 rows.extend((2,*[rng.getrandbits(64) for _ in range(3)]) for _ in range(512))
 rows.extend((0,d,k,x) for d in (0,1) for k in range(64) for x in (0,M,*[1<<j for j in range(64)],*[rng.getrandbits(64) for _ in range(4)]))
 def expectation(rows):
  return pack(*(oracle(pows,max(0,n-i) if kind==2 else M-(1<<i) if n else 1<<i,x) for kind,n,i,x in rows))
 def payload(mode,rows):return pack(mode,len(rows),*(v for row in rows for v in row))
 want=expectation(rows)
 for mode in (1,2):execute(paths["lazy"],payload(mode,rows),want)
 for data in (pack(0,0),pack(3,0),pack(2,1,3,0,0,0),pack(2,1,0,2,0,0),pack(2,1,0,0,64,0)):
  assert run(paths["lazy"],data)==(65,b"")
 raw_count=0
 for case in ("small","medium","wide","mixed"):
  for count in (1,128,4096):
   samples=[]
   for j in range(count):
    n=rng.randrange(17) if case=="small" else rng.randrange(65536) if case=="medium" else rng.getrandbits(64) if case=="wide" else (rng.randrange(17) if j%2 else M-rng.randrange(1024))
    samples.append((2,n,0,rng.getrandbits(64)))
   want=expectation(samples);data=payload(2,samples);raw={k:[] for k in paths}
   for j in range(9):
    order=list(paths);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();execute(paths[k],data,want);dt=time.perf_counter_ns()-start
     if j>=2:raw[k].append(dt)
   med={k:statistics.median(v) for k,v in raw.items()};raw_count+=14
   print("STC_S258_RAW",json.dumps({"lane":"lazy","policy":policy,"cpu":cpu(),"case":case,"count":count,"scope":"cold process incl table construction and IO","raw_ns":raw,"median_ns":med,"speedup":med["eager"]/med["lazy"]}),flush=True)
 print("STC_S258_ACCEPT",json.dumps({"lane":"lazy","policy":policy,"cpu":cpu(),"oracle":2*len(rows),"negative":5,"raw":raw_count,"elf_sha256":sha(paths["lazy"].read_bytes()),"pure_STC":True,"mode0":"rejected intentionally; table export not supported"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pipeline":pipeline(c,t,pows,oracle)
 elif lane=="abi":abi(c,t,pows,oracle)
 else:lazy(c,t,pows,oracle,int(lane.split("-")[1]))
