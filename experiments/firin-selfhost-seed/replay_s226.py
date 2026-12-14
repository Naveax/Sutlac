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
 if lane=="split":
  path=build("xor_s226_split");rows=split_rows()
  want=pack(*(v for n,x,a in rows for v in (xor(n,x,a),admission(n,x,a))))
  for mode in range(3):check(path,pack(mode)+payload(rows),want)
  counts=[sum(admission(*v)==k for v in rows) for k in range(3)]
  print("STC_S226_ACCEPT",json.dumps({"rows":len(rows),"oracle":3*len(rows),"admission":3*len(rows),"paths":counts,"modes":["floor_control","split","quick_pow2_split"],"runtime_C":False}),flush=True)
  rng=random.Random(226)
  for n in (127,256,1024,32749,1048576,16777216):
   for a in (0,1,M,22,0x4000000000000001,0x3fffffffffffffff,0x100000001,0x9e3779b97f4a7c15):
    inp=[(n,rng.getrandbits(64),a) for _ in range(128)]
    want=pack(*(v for row in inp for v in (xor(*row),admission(*row))))
    raw={str(mode):sample(path,pack(mode)+payload(inp),want) for mode in range(3)}
    print("STC_S226_RAW",json.dumps({"n":n,"a":hex(a),"raw_ns":raw,"count":128,"scope":"cold batch including IO"}),flush=True)
 elif lane=="window":
  rows=window_rows();want=pack(*(oracle(pows,max(0,n-i),x) for n,i,x in rows))
  paths={k:build("gf2_s227_"+k) for k in ("w2","w4","w4u4","w4branch")}
  for p in paths.values():check(p,payload(rows),want)
  gen=build("gf2_s212_coeff_generator");words=0
  for width in (2,4):
   got=run(gen,pack(width));vals=[v[0] for v in struct.iter_unpack("<Q",got)]
   rad=1<<width;full=[v for k in range(0,len(vals),rad-1) for v in (1,*vals[k:k+rad-1])]
   assert full==tables(width);words+=len(full)
   # Independent original S199 basis proof for every coefficient and every bit.
   basis=[tuple(oracle(pows,k,1<<j) for j in range(64)) for k in range(64)]
   for idx,p in enumerate(full):
    rev=idx>=len(full)//2;local=idx%(len(full)//2);n=(local%rad)<<(width*(local//rad));n=M-n if rev else n
    for bit in range(64):
     z=0;q=p
     while q:
      b=q&-q;z^=basis[b.bit_length()-1][bit];q^=b
     assert z==oracle(pows,n,1<<bit)
  print("STC_S227_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows)*len(paths),"coefficient_words":words,"coefficient_basis_checks":words*64,"runtime_C":False,"assembly_ABI":"OPEN"}),flush=True)
  rng=random.Random(227)
  for n in (16,256,32749,1<<40,0xaaaaaaaaaaaaaaaa):
   inp=[(n,0,rng.getrandbits(64)) for _ in range(128)]
   w=pack(*(oracle(pows,n,x) for n,i,x in inp));raw={k:sample(p,payload(inp),w) for k,p in paths.items()}
   print("STC_S227_RAW",json.dumps({"n":str(n),"raw_ns":raw,"count":128,"scope":"cold batch including IO"}),flush=True)
 elif lane=="native_split":
  os.chdir(t);base=origbase();(t/"base.bin").write_bytes(base)
  specs=(("split","s195_split.S",1856,"af1256259c2e9b9909286d9ea58946662ae07ccb14b70cd79d8ecb476b8d50b9"),("leaf","s197_leaf.S",1856,"bcba06e4d0fe83d6c5e9379149f1650629d17c10b18d2ae62477247e7feff1c1"),("filter","s197_filter.S",1928,"681582a53d0bb6c8a1b3798da0f480130304424ab4b38c6d076e10c231128440"),("fast","s198_fast.S",1880,"4df62dbcfba158cac6c9fb39e16a5e31abd70332653bdca072ef9737c4887ff4"),("unit","s198_unit.S",1904,"42dbae7ae51c7dfb517cc7c72f4307323680eb5d29c7841de3bcc1ead842b8d1"))
  paths={"base":emit("base",base)}
  for name,src,size,pin in specs:paths[name]=emit(name,assemble(name,src,size,pin))
  rows=split_rows();want=pack(*(xor(*row) for row in rows))
  for p in paths.values():check(p,payload(rows),want)
  print("STC_S228_ACCEPT",json.dumps({"family":"S195-S198","rows":len(rows),"oracle":len(rows)*len(paths),"variants":list(paths),"runtime_C":False,"exact_opcode":True,"separate_ABI_replay":"OPEN"}),flush=True)
 elif lane in ("simd","closed"):
  os.chdir(t)
  sets={}
  if lane=="closed":
   generate179();sets["closed"]={n:(t/(n+".bin")).read_bytes() for n in ("base","branch","cmov","parity")}
  else:
   generate178();sets["s178"]={n:(t/(n+".bin")).read_bytes() for n in ("base","u2","u4","l6","l7")}
   for mode in ("wide","adaptive"):
    patch192(mode);sets[mode]={n:(t/(n+".bin")).read_bytes() for n in ("base","u2","u4","l6","l7")}
  rows=simd_rows(lane=="closed");extra=full_rows()
  # Original bounded corpus oracle is independently brute-force-equivalent floor math.
  for name,variants in sets.items():
   paths={n:emit(name+"-"+n,b) for n,b in variants.items()}
   want=pack(*(xor(*row) for row in rows));wide=pack(*(xor(*row) for row in extra))
   for p in paths.values():
    check(p,payload(rows),want);check(p,payload(extra),wide)
   print("STC_S228_ACCEPT",json.dumps({"family":name,"rows":len(rows),"wide_rows":len(extra),"oracle":(len(rows)+len(extra))*len(paths),"variants":list(paths),"runtime_C":False,"exact_opcode":True,"separate_ABI_replay":"OPEN"}),flush=True)
   rng=random.Random(228)
   for n in (127,256,1024,32749):
    for a in (22,0x9e3779b97f4a7c15,0x4000000000000001):
     inp=[(n,rng.getrandbits(64),a) for _ in range(128)];want=pack(*(xor(*row) for row in inp))
     raw={k:sample(p,payload(inp),want) for k,p in paths.items()}
     print("STC_S228_RAW",json.dumps({"family":name,"n":n,"a":hex(a),"count":128,"raw_ns":raw,"scope":"cold batch including IO"}),flush=True)
 else:raise AssertionError(lane)
