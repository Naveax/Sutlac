"""S238 opt-in checked native DIVREM/MULADD lowering of exact S237 STC sources.
No public syntax change, no C runtime, no general optimizer acceptance."""
import hashlib,json,random,statistics,struct,subprocess,time
from test_stc_lea_muladd import compile_stc,source,put,pack,parser,run
from replay_s233 import bounded,wide,payload,expected,execute,M
MARK=0x235238fa019827ab
PINS={"xor_s237_radix16.stc":"3eb7c6f975c9e595f2b310dbef1bb1352d1a7b07","div_s236_radix.stc":"f2414060f961d4a4f85c9c1af1b9aa08bc83f8c7"}
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def splice(raw,lo,hi,repl):
 assert len(raw)%8==0
 w=struct.unpack("<"+"Q"*(len(raw)//8),raw)
 assert w[:3]==(0,0,0) and len(w)==4+2*w[3]
 ops=list(zip(w[4::2],w[5::2]))
 assert 0<=lo<hi<=len(ops)
 delta=len(repl)-(hi-lo)
 out=[]
 for i,(op,arg) in enumerate(ops):
  if i==lo:out.extend(repl)
  if lo<=i<hi:continue
  if op in (15,16):
   assert arg<=lo or hi<=arg,(i,arg,lo,hi)
   if arg>=hi:arg+=delta
  out.append((op,arg))
 return pack(0,0,0,len(out),*(v for pair in out for v in pair))
def lower(compiler,name,kind):
 src=source(name)
 assert gitblob(src)==PINS[name],(name,gitblob(src))
 lines=src.decode().splitlines()
 local={}
 for line in lines:
  if not line.startswith("let "):break
  ident=line[4:].split("=")[0];assert ident not in local;local[ident]=len(local)
 assert len(local)==(33 if name.startswith("xor") else 9)
 if kind=="fused":
  start=b"set u=aa%4294967296\n"
  end=b"set nn=q\n"
  op=47;args=("aa","nn","bb","mm")
 elif kind=="wide":
  start=b"set q=0\nset cnt=64\n"
  end=b"set nn=q\n" if name.startswith("xor") else b"write64 q\n"
  op=48;args=("high","low","mm")
 else:raise AssertionError(kind)
 assert src.count(start)==src.count(end)==1
 a=src.index(start);b=src.index(end,a);assert a<b
 assert b"set high=" in src[a:b] and b"set q=" in src[a:b]
 modified=src[:a]+("set q="+str(MARK)+"\n").encode()+src[b:]
 status,ir=parser(compiler,modified);assert status==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir)
 assert w[:3]==(0,0,0) and len(w)==4+2*w[3]
 ops=list(zip(w[4::2],w[5::2]))
 for i,line in enumerate(lines[:len(local)]):
  assert ops[2*i+1]==(7,i)
  assert ops[2*i]==((11,0) if line.endswith("=input64") else (1,int(line.split("=")[1])))
 marker=[(1,MARK),(8,local["q"])]
 matches=[i for i in range(len(ops)-1) if ops[i:i+2]==marker]
 assert len(matches)==1 and sum(v==MARK for _,v in ops)==1
 repl=[(6,local[x]) for x in args]+[(op,local["high"]),(8,local["q"])]
 lowered=splice(ir,matches[0],matches[0]+2,repl)
 status,image=run(compiler/"emitter",lowered);assert status==0 and image[:4]==b"\x7fELF"
 print("STC_S238_LOWER",json.dumps({"source":name,"source_git_blob":PINS[name],"kind":kind,"opcode":op,"local_indices":local,"original_region_sha256":sha(src[a:b]),"lowered_ir_sha256":sha(lowered),"bytes":len(image),"sha256":sha(image)}),flush=True)
 # No executable marker, exact checked opcode only.
 assert struct.pack("<Q",MARK) not in image
 return image
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane=="native-div"
 rng=random.Random(238)
 names={"r16":compile_stc(compiler,source("xor_s237_radix16.stc")),"wide":lower(compiler,"xor_s237_radix16.stc","wide"),"fused":lower(compiler,"xor_s237_radix16.stc","fused"),"div":lower(compiler,"div_s236_radix.stc","wide")}
 assert sha(names["r16"])=="0a7566a86e62ae1891156a933fbd02bbb3d0ac0811102186c3ecc65e3de661c5"
 paths={}
 for k,img in names.items():paths[k]=t/k;put(paths[k],img)
 # Exact earlier division corpus retained using original seed; additional full-width and carry edges.
 dr=random.Random(236);rows=[]
 for k in range(64):
  for m in {max(1,(1<<k)-1),1<<k,min(M,(1<<k)+1)}:
   for h in {0,m-1,m//2}:
    for l in (0,1,M,1<<63):rows.append((h,l,m))
 rows.extend((h,l,m) for m,h,l in ((dr.randrange(1,M+1),dr.getrandbits(64),dr.getrandbits(64)) for _ in range(8192)) if h<m)
 rows.extend([(M-1,M,M),(1<<63,0,M),(1<<63,M,(1<<63)+1)])
 for _ in range(8192):
  m=rng.randrange(1,M+1);rows.append((rng.randrange(m),rng.getrandbits(64),m))
 rows=sorted(set(rows));want=pack(*(v for h,l,m in rows for v in divmod((h<<64)+l,m)))
 execute(paths["div"],pack(2)+payload(rows),want)
 for mode,row in ((2,(0,0,0)),(3,(1,0,1)),(5,(0,0,1)),(1,(0,0,1))):
  q=subprocess.run([paths["div"]],input=pack(mode)+payload([row]),capture_output=True,timeout=12)
  assert q.returncode==65 and not q.stdout and not q.stderr
 a,b=bounded(),wide()
 extra=sorted({(n,x,s&M) for n in (0,1,2,3,127,256,32749,1<<32,1<<63,M)
 for s in (0,1,M,2,22,1<<32,(1<<61)-1,1<<61,(1<<61)+1,(1<<62)-1,1<<62,(1<<62)+1,1<<63,0x9e3779b97f4a7c15)
 for x in (0,1,M,1<<63,rng.getrandbits(64))}|{tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(2048)})
 for cases in (a,b,extra):
  data=payload(cases);want=expected(cases)
  for k in ("wide","fused"):
   for mode in range(6):execute(paths[k],pack(mode)+data,want)
 print("STC_S238_ACCEPT",json.dumps({"division_rows":len(rows),"division_outputs":2*len(rows),"negative":4,"xor_rows":len(a)+len(b)+len(extra),"xor_oracle":12*(len(a)+len(b)+len(extra)),"runtime_C":False,"frontend":"test_only_exact_source_lowering"}),flush=True)
 for n in (2,127,256,32749,1<<40,M):
  for stride in (0,1,M,1<<37,22,(1<<62)-1,0x9e3779b97f4a7c15,0xaaaaaaaaaaaaaaaa):
   rows=[(n,rng.getrandbits(64),stride) for _ in range(256)]
   data=pack(1)+payload(rows);want=expected(rows);raw={k:[] for k in ("r16","wide","fused")}
   for round in range(9):
    order=list(raw);rng.shuffle(order)
    for k in order:
     start=time.perf_counter_ns();execute(paths[k],data,want);elapsed=time.perf_counter_ns()-start
     if round>=2:raw[k].append(elapsed)
   med={k:statistics.median(v) for k,v in raw.items()}
   print("STC_S238_RAW",json.dumps({"n":str(n),"stride":hex(stride),"count":256,"scope":"cold batch including IO","raw_ns":raw,"median_ns":med,"speedup":{k:med["r16"]/med[k] for k in ("wide","fused")}}),flush=True)
