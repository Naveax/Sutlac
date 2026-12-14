"""S241 experimental GFNI affinity-bound process gate, native STC candidate.
Never expose trusted gate as user input; legacy row geometry only."""
import json,os,random,statistics,struct,subprocess,time
from test_stc_lea_muladd import source,put,pack,parser,run,ROOT
from replay_s233 import execute,M
from replay_s238 import sha,gitblob
from replay_s240 import emit_block,cpu,ORIGINAL_AFFINITY
from replay_s241_gfni import lower as old_lower,MARK
GATE_MARK=MARK+1
def lower_gate(compiler,src,locals):
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);na=w[0];pos=na+2
 assert w[na+1]==0 and w[pos]==0 and len(w)==pos+2+2*w[pos+1]
 ops=list(zip(w[pos+2::2],w[pos+3::2]))
 replacements={GATE_MARK:("gate",[(1,0),(1,0),(1,2),(50,0),(8,locals["gate"])]),MARK:("ob",[(6,locals["b"]),(6,locals["w"]),(6,locals["gate"]),(50,0),(8,locals["ob"])])}
 for marker,(dst,repl) in replacements.items():
  found=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,marker),(8,locals[dst])]]
  assert len(found)==1 and sum(v==marker for _,v in ops)==1
  i=found[0];hi=i+2;delta=len(repl)-2;out=[]
  for j,(op,v) in enumerate(ops):
   if j==i:out.extend(repl)
   if i<=j<hi:continue
   if op in (15,16):
    assert v<=i or v>=hi
    if v>=hi:v+=delta
   out.append((op,v))
  ops=out
 return pack(*w[:pos+1],len(ops),*(v for pair in ops for v in pair))
def run_cached(compiler,t,pows,oracle):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  src=source("gf2_s216_matrix_replay.stc");assert gitblob(src)=="56c6e8c6a109f345ce0212fbbd08e37d9e0ce1dc"
  loc={}
  for line in src.decode().splitlines():
   if line.startswith("array "):continue
   if not line.startswith("let "):break
   loc[line[4:].split("=")[0]]=len(loc)
  a=src.index(b"set ob=0\nset row=0\n");b=src.index(b"set z=z^(ob*weights[8*r])\n",a)
  marker=("set ob="+str(MARK)+"\n").encode()
  plain=src[:a]+marker+src[b:]
  assert plain.count(b"let err=0\n")==1
  modified=plain.replace(b"let err=0\n",b"let err=0\nlet gate=0\n"+("set gate="+str(GATE_MARK)+"\n").encode())
  loc["gate"]=len(loc)
  ir=lower_gate(compiler,modified,loc)
  primitive=("let mode=input64\nlet count=input64\nlet b=0\nlet w=0\nlet ob=0\nlet gate=0\nif mode==1\nset gate="+str(GATE_MARK)+"\nend\nwrite64 gate\nwhile 0<count\nset b=input64\nset w=input64\nset ob="+str(MARK)+"\nwrite64 ob\nset count=count-1\nend\nexit 0\n").encode()
  primitive_ir=lower_gate(compiler,primitive,{"b":2,"w":3,"ob":4,"gate":5})
  paths={}
  for k in ("swar","cached"):
   asm=t/(k+".S");obj=t/(k+".o");raw=t/(k+".bin")
   asm.write_text(".set GUARDED,0\n"+(ROOT/"s240_affine.S").read_text() if k=="swar" else (ROOT/"s241_affine_cached.S").read_text())
   subprocess.run([os.environ["CC"],"-c","-x","assembler",str(asm),"-o",str(obj)],check=True)
   subprocess.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
   block=raw.read_bytes();emit=emit_block(compiler,t,k,block)
   code=ir if k=="cached" else old_lower(compiler,plain,loc,MARK)
   st,img=run(emit,code);assert st==0 and img.count(block)==(2 if k=="cached" else 1)
   path=t/(k+"-matrix");put(path,img);paths[k]=path
   if k=="cached":
    st,probe=run(emit,primitive_ir);assert st==0 and probe.count(block)==2
    prim=t/"cached-row";put(prim,probe)
   print("STC_S241_PIN",json.dumps({"variant":k,"sha256":sha(img),"opcode_sha256":sha(block),"fixed_point":True}),flush=True)
  rng=random.Random(241);rows=[(b,w) for b in (0,1,2,127,128,255) for w in (0,M,0x8040201008040201,0x0101010101010101)]
  rows.extend((rng.randrange(256),rng.getrandbits(64)) for _ in range(16384))
  def ref(b,w):return sum(((b&((w>>(8*j))&255)).bit_count()&1)<<(7-j) for j in range(8))
  data=pack(len(rows),*(v for row in rows for v in row));want=pack(*(ref(*row) for row in rows))
  flags=next((l.split(":",1)[1].split() for l in open("/proc/cpuinfo") if l.startswith("flags")),[])
  execute(prim,pack(0)+data,pack(0)+want)
  proc=subprocess.run([prim],input=pack(1)+data,capture_output=True,timeout=60)
  assert proc.returncode==0 and not proc.stderr and proc.stdout[8:]==want
  gate=struct.unpack_from("<Q",proc.stdout)[0];assert gate in (0,1)
  if gate:assert "gfni" in flags
  multi=0
  if len(ORIGINAL_AFFINITY)>1:
   os.sched_setaffinity(0,set(sorted(ORIGINAL_AFFINITY)[:2]))
   try:execute(prim,pack(1)+data,pack(0)+want);multi=len(rows)
   finally:os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
  rng=random.Random(207);records=[];wanted=[]
  for d in (0,1):
   for k in range(64):
    for x in (0,M,*[1<<i for i in range(64)],*[rng.getrandbits(64) for _ in range(4)]):
     records.append((0,d,k,x));wanted.append(oracle(pows,M-(1<<k) if d else 1<<k,x))
  ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  runrows=[(n,x) for n in ns for x in (0,1,M,*[rng.getrandbits(64) for _ in range(8)])]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
  for n,x in runrows:records.append((1,n,0,x));wanted.append(oracle(pows,n,x))
  data=pack(2,len(records),*(v for row in records for v in row));want=pack(*wanted)
  execute(paths["cached"],data,want)
  print("STC_S241_ACCEPT",json.dumps({"cpu":cpu(),"gate":gate,"gfni_cpu_flag":"gfni" in flags,"primitive_oracle":2*len(rows),"multi_affinity_oracle":multi,"map_run_oracle":len(records),"runtime_C":False,"dynamic_affinity":"OPEN","avx512_geometry":"OPEN"}),flush=True)
  for n in (256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   xs=[rng.getrandbits(64) for _ in range(128)];data=pack(2,len(xs),*(v for x in xs for v in (1,n,0,x)));want=pack(*(oracle(pows,n,x) for x in xs))
   raw={k:[] for k in paths}
   for j in range(9):
    order=list(paths);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();execute(paths[k],data,want);dt=time.perf_counter_ns()-start
     if j>=2:raw[k].append(dt)
   print("STC_S241_RAW",json.dumps({"n":str(n),"count":128,"scope":"cold including map init and IO","gate":gate,"raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 finally:os.sched_setaffinity(0,orig)
