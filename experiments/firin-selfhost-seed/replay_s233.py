"""S233: S174 rejected prefix variants, portable STC and exact native replay."""
import hashlib,json,os,random,re,statistics,struct,subprocess,time
from test_stc_lea_muladd import compile_stc,source,put,pack,parser,run as tool_run
from s174_prefix_probe import generate,PINS,oracle
M=(1<<64)-1
def bounded():
 state=0x6c1eb4c22bfba72a
 def rnd():
  nonlocal state
  state^=(state<<13)&M;state^=state>>7;state^=(state<<17)&M
  return state
 rows=[]
 for i in range(16000):
  n=i%257 if i<8000 else rnd()%40000
  x=rnd();a=rnd()
  if i%8==0:a=0
  elif i%8==1:a=1<<(i%64)
  elif i%8==2:a=(-(1<<(i%64)))&M
  elif i%8==3:a=22
  elif i%8==4:a=M-2
  rows.append((n,x,a))
 return rows
def wide():
 r=random.Random(174);rows=set()
 for n in (0,1,2,3,4,127,256,32768,32769,1<<32,1<<63,M-1,M):
  for k in range(64):
   a=1<<k;rows.add((n,r.getrandbits(64),a));rows.add((n,r.getrandbits(64),(-a)&M))
 for _ in range(384):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
 assert len(rows)==2048
 return sorted(rows)
def payload(rows):return pack(len(rows),*(v for row in rows for v in row))
def expected(rows):return pack(*(oracle(*row) for row in rows))
def execute(path,data,want):
 q=subprocess.run([path],input=data,capture_output=True,timeout=300)
 assert q.returncode==0 and not q.stderr and q.stdout==want,(path,q.returncode,len(q.stdout),len(want),q.stderr[:200])
def sha(data):return hashlib.sha256(data).hexdigest()
def run_lane(lane,compiler,t,pows,gf2_oracle):
 paths={}
 if lane=="portable":
  src=source("xor_s233_prefix.stc");image=compile_stc(compiler,src)
  path=t/"prefix-stc";put(path,image)
  for mode in range(6):paths[str(mode)]=(path,pack(mode))
  q=subprocess.run([path],input=pack(6,0),capture_output=True,timeout=12)
  assert q.returncode==65 and not q.stdout and not q.stderr
  print("STC_S233_ELF",json.dumps({"name":"portable","bytes":len(image),"sha256":sha(image)}),flush=True)
 elif lane=="native":
  os.chdir(t);generate()
  rawsrc=b"let count=input64\nlet n=0\nlet x=0\nlet a=0\nwhile 0<count\nset n=input64\nset x=input64\nset a=input64\nwrite64 n\nset count=count-1\nend\nexit 0\n"
  status,raw=parser(compiler,rawsrc);assert status==0
  w=struct.unpack("<"+"Q"*(len(raw)//8),raw);assert w[:3]==(0,0,0)
  ops=list(zip(w[4::2],w[5::2]));assert len(ops)==w[3]
  inds=[i for i in range(len(ops)-1) if ops[i:i+2]==[(6,1),(9,0)]]
  assert len(inds)==1
  lo=inds[0];hi=lo+1
  def move(pair):
   op,v=pair
   if op in (15,16):
    assert v!=lo
    if v>=hi:v+=3
   return op,v
  new=[move(p) for p in ops[:lo]]+[(6,1),(6,2),(6,3),(50,0)]+[move(p) for p in ops[hi:]]
  ir=pack(0,0,0,len(new),*(v for pair in new for v in pair))
  for name,pin in PINS.items():
   block=(t/(name+".bin")).read_bytes();assert sha(block)==pin and len(block)%8==0
   src=source("emit_bootstrap_xorprog_shortexit.stc")
   matches=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src);assert len(matches)==1
   words=b"".join(b"write64 "+str(v[0]).encode()+b"\n" for v in struct.iter_unpack("<Q",block))
   src=src.replace(matches[0],words)
   assert src.count(b"set size=size+1296\n")==1
   src=src.replace(b"set size=size+1296\n",f"set size=size+{len(block)}\n".encode())
   emit=t/("emit-"+name);image=compile_stc(compiler,src);put(emit,image)
   status,own=parser(compiler,src);assert status==0 and tool_run(emit,own)==(0,image)
   status,elf=tool_run(emit,ir);assert status==0 and elf.count(block)==1
   path=t/("prefix-"+name);put(path,elf);paths[name]=(path,b"")
   print("STC_S233_ELF",json.dumps({"name":name,"bytes":len(elf),"sha256":sha(elf),"opcode_sha256":pin,"fixed_point":True}),flush=True)
 else:raise AssertionError(lane)
 a,b=bounded(),wide()
 assert len(a)==16000 and len(b)==2048
 for rows in (a,b):
  data=payload(rows);want=expected(rows)
  for path,prefix in paths.values():execute(path,prefix+data,want)
 print("STC_S233_ACCEPT",json.dumps({"lane":lane,"bounded_rows":len(a),"wide_rows":len(b),"unique_inputs":len(set(a+b)),"oracle":(len(a)+len(b))*len(paths),"variants":list(paths),"runtime_C":False,"standalone_ABI":"OPEN"}),flush=True)
 rng=random.Random(233)
 for n in (0,1,2,127,256,32749,1<<40):
  for stride in (0,1,M,1<<37,(-(1<<37))&M,22,0x9e3779b97f4a7c15):
   rows=[(n,rng.getrandbits(64),stride) for _ in range(64)]
   data=payload(rows);want=expected(rows);raw={k:[] for k in paths}
   for round in range(9):
    order=list(paths);rng.shuffle(order)
    for k in order:
     path,prefix=paths[k];start=time.perf_counter_ns()
     execute(path,prefix+data,want);elapsed=time.perf_counter_ns()-start
     if round>=2:raw[k].append(elapsed)
   print("STC_S233_RAW",json.dumps({"n":str(n),"stride":hex(stride),"count":64,"scope":"cold batch including IO","raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()}}),flush=True)
