"""Historical STC replay: source-level candidates and separate byte-exact ISA lowering."""
import os,struct,random,json,time,subprocess,hashlib,re,pathlib
from test_stc_lea_muladd import compile_stc,source,put,pack,ROOT,parser,run as tool_run
from s199_gen import tables
from s178_sse2_probe import generate as generate178
from s192_sparse_probe import patch as patch192
from s179_probe import generate as generate179
M=(1<<64)-1
def floor(n,m,a,b):
 z=0
 while True:
  q,a=divmod(a,m);z+=n*(n-1)//2*q
  q,b=divmod(b,m);z+=n*q
  y=a*n+b
  if y<m:return z
  n,b=divmod(y,m);m,a=a,m
def xor(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
def split_rows():
 r=random.Random(194);rows=set()
 for k in range(2,64):
  for j in sorted({0,k//2,k-1}):
   for a in ((1<<k)+(1<<j),(1<<k)-(1<<j)):
    for n in (2,3,(1<<(k-j))-1,1<<(k-j),(1<<(k-j))+1):
     if n<=M:
      for x in (0,(1<<k)-1,r.getrandbits(64)):
       rows.add((n,x,a&M));rows.add((n,x,-a&M))
 rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(2048))
 for n in (0,1,2,3,256,32749,M):
  for a in (0,1,M,1<<63,0x4000000000000001,0x3fffffffffffffff):
   for x in (0,1,M):rows.add((n,x,a))
 return sorted(rows)
def admission(n,x,a):
 if n<2 or not a:return 0
 if a>>63:x=(x+(n-1)*a)&M;a=(-a)&M
 lo=a&-a;hi=a-lo;borrow=False
 if not hi:return 0
 if hi&(hi-1):
  hi=(a+lo)&M;borrow=True
  if not hi or hi&(hi-1):return 0
 if hi<=lo or n-1>(hi-1)//lo:return 0
 start=x&(hi-1);first=(start if borrow else hi-1-start)//lo+1
 return 1 if first>=n else 2
def window_rows():
 r=random.Random(199);ds=(0,1,2,8,16,17,31,32,33,255,256,257,1024,32749,1<<20,2**32-1,2**32,2**32+1,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x5555555555555555,M-3,M-2,M-1,M)
 rows={(n,i,x) for n in ds for i in (0,1,n,M) for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])}
 rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(4096));rows.update((r.getrandbits(64),0,r.getrandbits(64)) for _ in range(4096))
 return sorted(rows)
def simd_rows(closed=False):
 st=0x1b593d7b7a166891 if closed else 0x9c2ad47f108923eb
 def rnd():
  nonlocal st
  st^=(st<<13)&M;st^=st>>7;st^=(st<<17)&M
  return st
 rows=[]
 for i in range(16000 if closed else 12000):
  if closed:
   n=i if i<256 else rnd()%32770;x=rnd();a=1<<(i%64)
   if i&64:a=(-a)&M
   if i%7==0:a=rnd()
   if i%11==0:a=0
  else:
   n=i if i<512 else 32768-i%512 if i<1024 else 1024+i%128 if i<2048 else rnd()%40000;x=rnd();a=rnd()
   if i%8==0:a=0
   if i%8==1:a=1<<(i%64)
   if i%8==2:a=(-(1<<(i%64)))&M
   if i%8==3:a=22
   if i%8==4:a=M-2
  rows.append((n,x,a))
 return rows
def full_rows():
 r=random.Random(178);rows=set()
 for n in (0,1,2,255,256,32768,32769,2**32,2**63,M-1,M):
  for k in range(64):
   for a in (1<<k,(-(1<<k))&M):rows.add((n,r.getrandbits(64),a))
 for _ in range(640):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
 assert len(rows)==2048
 return sorted(rows)
def run_lane(lane,compiler,t,pows,oracle):
 def build(name):
  path=t/name;elf=compile_stc(compiler,source(name+".stc"));put(path,elf)
  return path
 def run(path,data):
  q=subprocess.run([path],input=data,capture_output=True,timeout=300)
  assert q.returncode==0 and not q.stderr,(path,q.returncode,q.stderr[:300])
  return q.stdout
 def check(path,data,want):
  got=run(path,data);assert len(got)==len(want),(path,len(got),len(want))
  if got!=want:
   i=next(i for i,(a,b) in enumerate(zip(got,want)) if a!=b)
   raise AssertionError((str(path),i,got[i:i+8].hex(),want[i:i+8].hex()))
 def payload(rows):return pack(len(rows),*(v for row in rows for v in row))
 def sample(path,data,want):
  raw=[]
  for i in range(9):
   start=time.perf_counter_ns();check(path,data,want);elapsed=time.perf_counter_ns()-start
   if i>=2:raw.append(elapsed)
  return raw
 # Native batch program is parsed by STC; guarded test-only IR insertion replaces
 # exactly one write operand. The historic instruction block is emitted by STC.
 rawsrc=b"let count=input64\nlet n=0\nlet x=0\nlet a=0\nwhile 0<count\nset n=input64\nset x=input64\nset a=input64\nwrite64 n\nset count=count-1\nend\nexit 0\n"
 def ir_for(op):
  st,raw=parser(compiler,rawsrc);assert st==0
  w=struct.unpack("<"+"Q"*(len(raw)//8),raw);assert w[:3]==(0,0,0)
  ops=list(zip(w[4::2],w[5::2]));assert len(ops)==w[3]
  inds=[i for i in range(len(ops)-1) if ops[i:i+2]==[(6,1),(9,0)]]
  assert len(inds)==1
  lo=inds[0];hi=lo+1
  replacement=[(6,1),(6,2),(6,3),(op,0)];delta=len(replacement)-1
  def move(pair):
   o,v=pair
   if o in (15,16) and v>=hi:v+=delta
   return o,v
  new=[move(p) for p in ops[:lo]]+replacement+[move(p) for p in ops[hi:]]
  return pack(0,0,0,len(new),*(v for p in new for v in p))
 def emit(name,block,op=50):
  src=source("emit_bootstrap_xorprog_shortexit.stc" if op==50 else "emit_bootstrap_gf2_compact.stc")
  old=1296 if op==50 else 2864
  pat=rb"if op=="+str(op).encode()+rb"\n((?:write64 [0-9]+\n)+)end"
  matches=re.findall(pat,src);assert len(matches)==1
  assert len(block)%8==0
  words=b"".join(b"write64 "+str(v[0]).encode()+b"\n" for v in struct.iter_unpack("<Q",block))
  src=src.replace(matches[0],words)
  key=f"set size=size+{old}\n".encode();assert src.count(key)==1
  src=src.replace(key,f"set size=size+{len(block)}\n".encode())
  emitpath=t/("emitter-"+name);image=compile_stc(compiler,src);put(emitpath,image)
  # New emitter reproduces itself using the unchanged self-host lexer/parser.
  st,own_ir=parser(compiler,src);assert st==0
  assert tool_run(emitpath,own_ir)==(0,image)
  st,elf=tool_run(emitpath,ir_for(op));assert st==0 and elf.count(block)==1
  path=t/name;put(path,elf)
  print("STC_S228_ELF",json.dumps({"name":name,"opcode_bytes":len(block),"opcode_sha256":hashlib.sha256(block).hexdigest(),"elf_sha256":hashlib.sha256(elf).hexdigest(),"fixed_point":True}),flush=True)
  return path
 def origbase():
  return b"".join(int(v.split()[1]).to_bytes(8,"little") for v in re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",source("emit_bootstrap_xorprog_shortexit.stc"))[0].splitlines())
 def assemble(name,src,size,pin,flags=()):
  obj=t/(name+".o");out=t/(name+".bin")
  subprocess.run(["gcc","-c",*flags,ROOT/src,"-o",obj],check=True)
  subprocess.run(["objcopy","-O","binary","-j",".text",obj,out],check=True)
  b=out.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==pin
  assert "There are no relocations" in subprocess.check_output(["readelf","-r",obj],text=True)
  return b
 if lane=="arena":
  import resource
  from test_stc_lea_muladd import build as build_tools,exact_rebuild,LEX
  oldp=compiler
  # Candidate only; default parser and emitter never modified.
  names=(LEX,"parse_bootstrap_s229_largearena.stc","emit_bootstrap_s229_largearena.stc")
  large=build_tools(oldp,t/"arena-bootstrap",names)
  large=exact_rebuild(large,t/"arena-fixed",names)
  assert resource.getrlimit(resource.RLIMIT_STACK)[0]>=8*1024*1024 or resource.getrlimit(resource.RLIMIT_STACK)[0]==resource.RLIM_INFINITY
  # Old programs and old-limit arrays must have byte-identical IR and ELF.
  collateral=[b"let n=input64\nwrite64 n\nexit 0\n",b"array a[16384]\nset a[16383]=123\nwrite64 a[16383]\nexit 0\n",source("gf2_s216_matrix_replay.stc"),source("xor_s226_split.stc")]
  for src in collateral:
   assert compile_stc(oldp,src)==compile_stc(large,src)
  # Parser and emitter agree at the exact upper boundary and reject overlimit IR.
  invalid=[b"array a[65537]\nexit 0\n",b"".join(f"array a{i}[65536]\n".encode() for i in range(8))+b"array extra[1]\nexit 0\n",b"array a[0]\nexit 0\n"]
  for src in invalid:assert parser(large,src)==(65,b"")
  for lengths in ([65537],[65536]*8+[1],[0]):
   ir=pack(len(lengths),*lengths,0,0,2,1,0,10,0)
   assert tool_run(large/"emitter",ir)==(65,b"")
  src=b"".join(f"array a{i}[65536]\n".encode() for i in range(8))
  src+=b"let i=input64\n"
  for i in range(8):src+=f"set a{i}[0]={i+1}\nset a{i}[65535]={i+101}\n".encode()
  for i in range(8):src+=f"write64 a{i}[0]\nwrite64 a{i}[65535]\n".encode()
  src+=b"write64 a7[i]\nexit 0\n"
  path=t/"arena-boundary";put(path,compile_stc(large,src))
  assert parser(oldp,src)==(65,b"")
  want=pack(*(v for i in range(8) for v in (i+1,i+101)),108)
  check(path,pack(65535),want)
  q=subprocess.run([path],input=pack(65536),capture_output=True,timeout=12)
  # Existing array-module runtime contract: out-of-bounds exits 76.
  assert q.returncode==76 and not q.stderr and q.stdout==want[:-8],(q.returncode,len(q.stdout),q.stderr)
  from s200_gen import generate
  generator=build("gf2_s217_maps_generator");table=run(generator,pack(2,8,0))
  assert len(table)==4194304 and table==generate(2,8)
  engine=t/"tab28";put(engine,compile_stc(large,source("gf2_s229_tab28.stc")))
  r=random.Random(200);ds=(0,1,2,8,16,17,31,32,33,255,256,257,1024,32749,1<<20,2**32-1,2**32,2**32+1,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x5555555555555555,M-3,M-2,M-1,M)
  rows={(n,i,x) for n in ds for i in (0,1,n,M) for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])}
  rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(4096));rows.update((r.getrandbits(64),0,r.getrandbits(64)) for _ in range(4096))
  rows=sorted(rows);assert len(rows)==9327
  want=pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows));data=pack(2,8,0,0,len(rows))+table+pack(*(v for row in rows for v in row))
  check(engine,data,want)
  print("STC_S229_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows),"table_words":len(table)//8,"arena_bytes":4194304,"collateral":len(collateral),"negative_parser":len(invalid),"negative_ir":3,"oob":1,"fixed_point":True,"stack_limit":resource.getrlimit(resource.RLIMIT_STACK)[0],"runtime_C":False,"production":False}),flush=True)
  for n in (256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   inp=[(n,0,r.getrandbits(64)) for _ in range(4096)]
   want=pack(*(oracle(pows,n,x) for n,i,x in inp));data=pack(2,8,0,0,len(inp))+table+pack(*(v for row in inp for v in row))
   print("STC_S229_RAW",json.dumps({"n":str(n),"count":len(inp),"raw_ns":sample(engine,data,want),"scope":"cold batch incl 4MiB table load and IO"}),flush=True)
 elif lane=="native_window":
  os.chdir(t);gen=build("gf2_s212_coeff_generator")
  for width,pin in ((2,"53674b0767bbcf951b6bf0452001afc93142ef944ade0f024ff07ff6c7a6cace"),(4,"763552dbf8708c2b50568a2d5253464b06e80e3946a9283bc1417225438c68f8")):
   vals=[v[0] for v in struct.iter_unpack("<Q",run(gen,pack(width)))]
   rad=1<<width;full=pack(*(v for k in range(0,len(vals),rad-1) for v in (1,*vals[k:k+rad-1])))
   assert hashlib.sha256(full).hexdigest()==pin
   (t/f"coeff{width}.bin").write_bytes(full)
  specs=(("w2",2,1,1,2424,"affb11c3f268310d749468b1c4842647e65ae80542522c092e8d9f8417167fc9"),("w4",4,1,1,4480,"edd67142a57ed7256f22a7705bf99d8622539d6927a22d07c144cef1f5639cbb"),("w4u4",4,4,1,4616,"ff1ea502f349475a786ab457c2626c2912360e92dc334504694f051d6d47fbc6"),("w4branch",4,1,0,4480,"a050632f29d30b978f51f8b16c0d681b8bf9d98c5f0c649a1bbbcbe62b073ed5"))
  paths={}
  for name,w,u,m,size,pin in specs:
   b=assemble(name,"s199_jump.S",size,pin,(f"-Wa,--defsym,WIDTH={w},--defsym,UNROLL={u},--defsym,MASKED={m}",))
   assert b.endswith((t/f"coeff{w}.bin").read_bytes())
   paths[name]=emit(name,b,52)
  rows=window_rows();want=pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows))
  for path in paths.values():check(path,payload(rows),want)
  print("STC_S230_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows)*len(paths),"variants":list(paths),"coefficient_generation":"STC","exact_historical_opcode":True,"standalone_ABI":"OPEN","runtime_C":False}),flush=True)
  r=random.Random(230)
  for n in (16,256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   inp=[(n,0,r.getrandbits(64)) for _ in range(1024)];want=pack(*(oracle(pows,n,x) for n,i,x in inp))
   raw={k:sample(path,payload(inp),want) for k,path in paths.items()}
   print("STC_S230_RAW",json.dumps({"n":str(n),"count":len(inp),"raw_ns":raw,"scope":"cold batch incl IO"}),flush=True)
 elif lane=="closed_exact":
  os.chdir(t);generate179()
  paths={n:emit("s179-"+n,(t/(n+".bin")).read_bytes()) for n in ("base","branch","cmov","parity")}
  r=random.Random(179);rows=set()
  for n in (0,1,2,3,255,256,32768,32769,2**32,2**63,M-1,M):
   for k in range(64):
    for a in (1<<k,(-(1<<k))&M):rows.add((n,r.getrandbits(64),a))
  for _ in range(512):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
  rows=sorted(rows);assert len(rows)==2048
  want=pack(*(xor(*row) for row in rows))
  for path in paths.values():check(path,payload(rows),want)
  print("STC_S231_ACCEPT",json.dumps({"family":"S179 original full-u64 seed179","rows":len(rows),"oracle":len(rows)*len(paths),"variants":list(paths),"runtime_C":False,"standalone_ABI":"OPEN"}),flush=True)
 else:raise AssertionError(lane)
