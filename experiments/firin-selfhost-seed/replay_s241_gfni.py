"""S207 byte-affine hardware replay using STC-produced map and checked legacy GFNI.
This is eight-bit row geometry, not the historical AVX512 8-row vector geometry."""
import json,random,statistics,struct,subprocess,time,os
from test_stc_lea_muladd import source,put,pack,parser,run,ROOT
from replay_s233 import execute,M
from replay_s238 import sha,gitblob
from replay_s240 import emit_block,cpu
MARK=0x240207123456789a
def lower(compiler,src,local,marker):
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);na=w[0];pos=na+2
 assert w[na+1]==0 and w[pos]==0 and len(w)==pos+2+2*w[pos+1]
 ops=list(zip(w[pos+2::2],w[pos+3::2]))
 matches=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,MARK),(8,local["ob"])]]
 assert len(matches)==1 and sum(v==MARK for _,v in ops)==1
 i=matches[0];hi=i+2;repl=[(6,local["b"]),(6,local["w"]),(1,0),(50,0),(8,local["ob"])]
 delta=len(repl)-2;out=[]
 for j,(op,v) in enumerate(ops):
  if j==i:out.extend(repl)
  if i<=j<hi:continue
  if op in (15,16):
   assert v<=i or v>=hi
   if v>=hi:v+=delta
  out.append((op,v))
 return pack(*w[:pos+1],len(out),*(v for pair in out for v in pair))
def run_gfni(compiler,t,pows,oracle):
 src=source("gf2_s216_matrix_replay.stc");assert gitblob(src)=="56c6e8c6a109f345ce0212fbbd08e37d9e0ce1dc"
 local={}
 for line in src.decode().splitlines():
  if line.startswith("array "):continue
  if not line.startswith("let "):break
  local[line[4:].split("=")[0]]=len(local)
 a=src.index(b"set ob=0\nset row=0\n");b=src.index(b"set z=z^(ob*weights[8*r])\n",a)
 assert src.count(b"set ob=0\nset row=0\n")==1
 modified=src[:a]+("set ob="+str(MARK)+"\n").encode()+src[b:]
 ir=lower(compiler,modified,local,MARK)
 primitive=b"let count=input64\nlet b=0\nlet w=0\nlet ob=0\nwhile 0<count\nset b=input64\nset w=input64\nset ob="+str(MARK).encode()+b"\nwrite64 ob\nset count=count-1\nend\nexit 0\n"
 primitive_ir=lower(compiler,primitive,{"b":1,"w":2,"ob":3},MARK)
 paths={};probes={}
 for k,guarded in (("swar",0),("gfni-guarded",1)):
  obj=t/(k+".o");raw=t/(k+".bin")
  asm=t/(k+".S");asm.write_text(f".set GUARDED,{guarded}\n"+(ROOT/"s240_affine.S").read_text())
  subprocess.run([os.environ["CC"],"-c","-x","assembler",str(asm),"-o",str(obj)],check=True)
  subprocess.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
  block=raw.read_bytes();emit=emit_block(compiler,t,k,block)
  for label,code,where in (("matrix",ir,paths),("row",primitive_ir,probes)):
   st,img=run(emit,code);assert st==0 and img.count(block)==1 and struct.pack("<Q",MARK) not in img
   path=t/(k+"-"+label);put(path,img);where[k]=path
   print("STC_S240_GFNI_PIN",json.dumps({"variant":k,"kind":label,"bytes":len(img),"sha256":sha(img),"opcode_sha256":sha(block),"fixed_point":True}),flush=True)
 rng=random.Random(240);rows=[(b,w) for b in (0,1,2,127,128,255) for w in (0,M,0x8040201008040201,0x0101010101010101)]
 rows.extend((rng.randrange(256),rng.getrandbits(64)) for _ in range(8192))
 def ref(b,w):return sum(((b&((w>>(8*j))&255)).bit_count()&1)<<(7-j) for j in range(8))
 data=pack(len(rows),*(v for row in rows for v in row));want=pack(*(ref(*row) for row in rows))
 for path in probes.values():execute(path,data,want)
 from s206_gen import generate as matrix_reference
 vals=struct.unpack("<8192Q",matrix_reference());aff=[]
 for base in range(0,8192,64):
  for c in range(8):
   for r in range(8):
    z=0
    for i in range(8):
     for j in range(8):z|=((vals[base+8*c+j]>>(8*r+i))&1)<<(8*(7-i)+j)
    aff.append(z)
 rng=random.Random(207);records=[];wanted=[]
 for d in (0,1):
  for k in range(64):
   for x in (0,M,*[1<<i for i in range(64)],*[rng.getrandbits(64) for _ in range(4)]):
    records.append((0,d,k,x));wanted.append(oracle(pows,M-(1<<k) if d else 1<<k,x))
 ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
 runrows=[(n,x) for n in ns for x in (0,1,M,*[rng.getrandbits(64) for _ in range(8)])]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
 for n,x in runrows:records.append((1,n,0,x));wanted.append(oracle(pows,n,x))
 data=pack(2,len(records),*(v for row in records for v in row));want=pack(*wanted)
 for path in paths.values():
  execute(path,pack(3,0),pack(*aff));execute(path,data,want)
 flags=next((l.split(":",1)[1].split() for l in open("/proc/cpuinfo") if l.startswith("flags")),[])
 print("STC_S240_GFNI_ACCEPT",json.dumps({"cpu":cpu(),"gfni_cpu_flag":"gfni" in flags,"map_rows":8960,"run_rows":len(runrows),"row_primitive_oracle":2*len(rows),"map_run_oracle":2*len(records),"table_words":2*len(aff),"forced_scalar":True,"hardware_branch_trace":"NOT_COLLECTED","avx512_geometry":"OPEN","runtime_C":False}),flush=True)
 for n in (256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
  xs=[rng.getrandbits(64) for _ in range(128)];data=pack(2,len(xs),*(v for x in xs for v in (1,n,0,x)));want=pack(*(oracle(pows,n,x) for x in xs))
  raw={k:[] for k in paths}
  for j in range(7):
   order=list(paths);rng.shuffle(order)
   for k in order:
    start=time.perf_counter_ns();execute(paths[k],data,want);dt=time.perf_counter_ns()-start
    if j>=2:raw[k].append(dt)
  print("STC_S240_GFNI_RAW",json.dumps({"n":str(n),"count":128,"scope":"cold including STC map init and IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
