"""S240 independent historical native STC replay lanes.
Historical assembler only reproduces pinned blocks. Candidate runtime is STC ELF.
Pinned-affinity diagnostics are not production ISA or standalone ABI acceptance."""
import hashlib,json,os,pathlib,random,re,statistics,struct,subprocess,time
from test_stc_lea_muladd import compile_stc,source,put,pack,parser,run,ROOT
from replay_s233 import payload,expected,execute,M
from replay_s238 import sha,splice
ORIGINAL_AFFINITY=os.sched_getaffinity(0)
def base_ir(compiler):
 src=b"let count=input64\nlet n=0\nlet x=0\nlet a=0\nwhile 0<count\nset n=input64\nset x=input64\nset a=input64\nwrite64 n\nset count=count-1\nend\nexit 0\n"
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);assert w[:3]==(0,0,0)
 ops=list(zip(w[4::2],w[5::2]));matches=[i for i in range(len(ops)-1) if ops[i:i+2]==[(6,1),(9,0)]]
 assert len(matches)==1
 i=matches[0];return splice(ir,i,i+1,[(6,1),(6,2),(6,3),(50,0)])
def emit_block(compiler,t,label,block,affinity=False):
 name="emit_bootstrap_xorprog_affinity.stc" if affinity else "emit_bootstrap_xorprog_shortexit.stc"
 src=source(name);matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src)
 assert len(matches)==1 and len(block)%8==0
 old=2088 if affinity else 1296
 assert len(matches[0].splitlines())*8==old
 words=b"".join(b"write64 "+str(x[0]).encode()+b"\n" for x in struct.iter_unpack("<Q",block))
 src=src.replace(matches[0],words)
 needle=f"set size=size+{old}\n".encode();assert src.count(needle)==1
 src=src.replace(needle,f"set size=size+{len(block)}\n".encode())
 emit=t/("emitter-"+label);image=compile_stc(compiler,src);put(emit,image)
 st,ir=parser(compiler,src);assert st==0 and run(emit,ir)==(0,image)
 return emit
def cpu():
 return next((l.split(":",1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")),"unknown")
def feature_gate(t):
 # Independent historical CPUID/XGETBV probe, not part of candidate runtime.
 f=t/"gate.c";f.write_text('#include <stdio.h>\nextern unsigned s170_isa_detect(void);\nint main(void){printf("%u\\n",s170_isa_detect());return 0;}\n')
 e=t/"gate";subprocess.run([os.environ["CC"],"-O2",str(f),str(ROOT/"s170_isa_gate.S"),"-o",str(e)],check=True)
 return int(subprocess.check_output([e],text=True))
def corpus(lane):
 state={"s170":0xd98b8c729f32aa21,"s172":0xb8e13a91f4fd0123,"s173":0x764a3014b5acde71,"s176":0x5ee08ab218766ed5}[lane]
 def rnd():
  nonlocal state
  state^=(state<<13)&M;state^=state>>7;state^=(state<<17)&M;return state
 rows=[]
 for i in range({"s170":2500,"s172":4000,"s173":6000,"s176":8192}[lane]):
  if lane=="s170":n=i if i<128 else 32768-(i-128) if i<256 else rnd()%40000
  elif lane in ("s172","s173"):n=i if i<512 else 32768-(i-512) if i<1024 else rnd()%40000
  else:n=i if i<1024 else 1024+i%32 if i<2048 else 32768-i%32 if i<3072 else rnd()%40000
  x=rnd();a=rnd();k=i%(9 if lane=="s176" else 8)
  if k==0:a=0
  elif k==1:a=1<<(i%64)
  elif k==2:a=(-(1<<(i%64)))&M
  elif k==3:a=22
  elif k==4:a=M-2
  elif k==5 and lane=="s176":a=0x9e3779b97f4a7c15
  rows.append((n,x,a))
 return rows
def native_lane(lane,compiler,t):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 cwd=pathlib.Path.cwd()
 try:
  mask=feature_gate(t);os.chdir(t)
  blocks={};aff=lane!="s170"
  if lane=="s170":
   from s170_simd_probe import generate,PINS
   generate()
   blocks={"base":(t/"base.bin").read_bytes()}
   assert sha(blocks["base"])=="512f4316fd1f44a2a5d52add0cce12a5e786276908b6d17b02bd286d5b1d5386"
   for k,pin in PINS.items():
    b=(t/(k+".bin")).read_bytes();assert sha(b)==pin;blocks[k]=b
  elif lane=="s172":
   from s172_cache_probe import generate
   generate();b=(t/"candidate.bin").read_bytes()
   assert len(b)==1936 and sha(b)=="2f688a581eee37d1d3c80788fc31dc8e10069139ab3662f091b5ef4a365af691"
   blocks={"s172":b}
  elif lane=="s173":
   from s173_work_probe import generate,PIN
   generate();b=(t/"candidate.bin").read_bytes();assert len(b)==1976 and sha(b)==PIN;blocks={"s173":b}
  elif lane=="s176":
   from s176_vector_probe import generate,PINS
   generate()
   for k,(size,pin) in PINS.items():
    b=(t/(k+".bin")).read_bytes();assert len(b)==size and sha(b)==pin;blocks[k]=b
  else:raise AssertionError(lane)
  ir=base_ir(compiler);paths={}
  for k,b in blocks.items():
   emitter=emit_block(compiler,t,k,b,aff)
   st,elf=run(emitter,ir);assert st==0 and elf.count(b)==1
   path=t/("program-"+k);put(path,elf)
   print("STC_S240_PIN",json.dumps({"lane":lane,"variant":k,"opcode_bytes":len(b),"opcode_sha256":sha(b),"elf_sha256":sha(elf),"fixed_point":True}),flush=True)
   if lane=="s170" and k!="base" and mask!=3:continue
   paths[k]=path
  # Native S171 is a same-boundary control, not a new historical replay.
  if lane!="s170":
   st,elf=run(compiler/"emitter",ir);assert st==0
   paths["control"]=t/"s171-control";put(paths["control"],elf)
  rows=corpus(lane);data=payload(rows);want=expected(rows)
  for k in paths:
   if k!="control":execute(paths[k],data,want)
  repeated=[]
  if lane in ("s172","s173"):
   repeated=[(n,(x+j)&M,a) for n,x,a in rows for j in range(3)]
  elif lane=="s176":
   repeated=[(32749,i,0x9e3779b97f4a7c15) for i in range(128)]
  if repeated:
   data=payload(repeated);want=expected(repeated)
   for k in paths:
    if k!="control":execute(paths[k],data,want)
  multi=0
  if lane=="s176" and len(ORIGINAL_AFFINITY)>1:
   os.sched_setaffinity(0,set(sorted(ORIGINAL_AFFINITY)[:2]))
   try:
    for k in blocks:execute(paths[k],payload(rows),expected(rows));multi+=len(rows)
   finally:os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
  executed=len([k for k in paths if k!="control"])
  print("STC_S240_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"mask":mask,"original_rows":len(rows),"native_oracle":len(rows)*executed,"repeat_oracle":len(repeated)*executed,"multi_affinity_oracle":multi,"executed_variants":executed,"pinned_blocks":len(blocks),"standalone_ABI":"OPEN","hardware_branch_trace":"NOT_COLLECTED","runtime_C":False}),flush=True)
  rng=random.Random(240)
  for n in (127,1024,4096,20000,32749):
   for a in (22,0x9e3779b97f4a7c15):
    inputs=[(n,rng.getrandbits(64),a) for _ in range(256)];data=payload(inputs);want=expected(inputs)
    raw={k:[] for k in paths}
    for j in range(7):
     order=list(paths);rng.shuffle(order)
     for k in order:
      start=time.perf_counter_ns();execute(paths[k],data,want);dt=time.perf_counter_ns()-start
      if j>=2:raw[k].append(dt)
    print("STC_S240_RAW",json.dumps({"lane":lane,"n":n,"stride":hex(a),"count":256,"cpu":cpu(),"scope":"cold batch including IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
 finally:
  os.chdir(cwd);os.sched_setaffinity(0,orig)
def run_lane(lane,compiler,t,pows,gf2_oracle):
 if lane=="gfni":
  from replay_s240_gfni import run_gfni
  run_gfni(compiler,t,pows,gf2_oracle)
 else:native_lane(lane,compiler,t)
