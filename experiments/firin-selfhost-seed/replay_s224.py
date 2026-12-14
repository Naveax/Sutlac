"""S187-S189 replay in self-host STC. Hardware PCLMUL and warm C ABI are separate gates."""
import os,struct,random,json,time,subprocess,hashlib
from test_stc_lea_muladd import compile_stc,source,put,pack,ROOT
from s200_gen import generate as map_reference
M=(1<<64)-1;C1=0x123456789;C2=0x987654321
def run_lane(lane,compiler,t,pows,oracle):
 def build(name):
  path=t/name;elf=compile_stc(compiler,source(name+".stc"));put(path,elf)
  print("STC_REPLAY_ELF",json.dumps({"name":name,"bytes":len(elf),"sha256":hashlib.sha256(elf).hexdigest()}),flush=True)
  return path
 def run(path,data):
  q=subprocess.run([path],input=data,capture_output=True,timeout=600)
  assert q.returncode==0 and not q.stderr,(path,q.returncode,q.stderr[:300])
  return q.stdout
 def check(path,data,want):
  got=run(path,data);assert len(got)==len(want),(path,len(got),len(want))
  if got!=want:
   i=next(i for i,(a,b) in enumerate(zip(got,want)) if a!=b)
   raise AssertionError((str(path),i,got[i:i+8].hex(),want[i:i+8].hex()))
 def sample(path,data,want):
  raw=[]
  for i in range(9):
   start=time.perf_counter_ns();check(path,data,want);ns=time.perf_counter_ns()-start
   if i>=2:raw.append(ns)
  return raw
 if lane=="maps8":
  path=build("gf2_s224_maps");poly=build("gf2_s223_cyclic_poly")
  data=run(poly,pack(0,0));words=struct.unpack("<1154Q",data)
  p=words[0];to=words[130:386];from_=words[386:642];coeff=words[642:]
  def pmul(a,b):
   z=0
   while b:
    v=b&-b;z^=a<<(v.bit_length()-1);b^=v
   while z.bit_length()>64:z^=((1<<64)|p)<<(z.bit_length()-65)
   return z
  expected=[]
  for tab in (to,from_):
   for k in range(8):
    for j in range(256):expected.append(tab[k*32+(j&15)]^tab[k*32+16+(j>>4)])
  for d in range(2):
   for k in range(8):
    for j in range(256):expected.append(pmul(coeff[d*256+k*32+(j&15)],coeff[d*256+k*32+16+(j>>4)]))
  check(path,pack(0,0),pack(*expected))
  rng=random.Random(187);ns=(0,1,8,9,16,32,33,64,127,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])};rows.update((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096));rows=sorted(rows)
  data=pack(*(v for row in rows for v in row));want=pack(*(oracle(pows,n,x) for n,x in rows))
  for mode in range(4):check(path,pack(1,len(rows),*(v for n,x in rows for v in (mode,n,x))),want)
  check(poly,pack(1,len(rows))+data,want)
  gen=build("gf2_s222_tables");engine=build("gf2_s222_hybrid_runtime")
  tab=run(gen,pack(4,4,0));assert tab==map_reference(4,4)
  check(engine,pack(3,256,32,len(rows))+tab+data,want)
  print("STC_S224_ACCEPT",json.dumps({"original_rows":len(rows),"oracle":len(rows)*6,"new_table_words":len(expected),"pclmul_hardware":"OPEN","swar_lowering":"OPEN","runtime_C":False}),flush=True)
  for n in ns:
   xs=[rng.getrandbits(64) for _ in range(128)];want=pack(*(oracle(pows,n,x) for x in xs))
   raw={str(mode):sample(path,pack(1,len(xs),*(v for x in xs for v in (mode,n,x))),want) for mode in range(4)}
   print("STC_S224_RAW",json.dumps({"n":str(n),"raw_ns":raw,"scope":"cold batch incl init and IO","count":len(xs)}),flush=True)
 elif lane=="batch":
  engine=build("gf2_s225_batch");base=build("gf2_s225_baseline");dispatcher=build("gf2_s225_dispatch");gen=build("gf2_s222_tables")
  # Compact combo table excludes unused identity maps; exact retained entries verified.
  table=run(gen,pack(4,4,1));full=map_reference(4,4)
  assert len(table)==122880*8 and table==b"".join(full[(g*16+1)*2048:(g*16+16)*2048] for g in range(32))
  def select(fam,v,n,size):
   back=M-n
   if v==3:return 2 if size>=512 else 1 if size>=4 and n>8 and back>2 else 0
   if v==6:return 0 if n<=8 or back<=2 else 5 if size>=256 else 4 if size>=64 else 1 if size>=4 else 7
   return v
  ns=(0,1,8,9,32,255,256,257,32749,1<<40,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
  sizes=(0,1,2,3,4,16,64,511,512,1024,2048)
  for fam,variants in ((188,4),(189,7)):
   rng=random.Random(fam);requests=[];cases=0;checks=0;routes=[]
   for n in ns+tuple(rng.getrandbits(64) for _ in range(12)):
    for size in sizes:
     xs=[rng.getrandbits(64) for _ in range(size)];want=[oracle(pows,n,x) for x in xs]
     for v in range(variants):
      route=select(fam,v,n,size);routes.append((fam,v,n,size,route))
      for inplace in (0,1):requests.append((route,n,size,inplace,xs,want))
      cases+=1;checks+=2*size+2
   check(dispatcher,pack(len(routes),*(v for row in routes for v in row[:4])),pack(*(row[4] for row in routes)))
   for isbase in (True,False):
    selected=[row for row in requests if (row[0]==0)==isbase]
    # Chunk requests to cap allocation size; no omitted cases.
    for offset in range(0,len(selected),128):
     chunk=selected[offset:offset+128]
     if isbase:data=pack(len(chunk))+table+pack(*(v for route,n,size,inplace,xs,want in chunk for v in (n,size,inplace,*xs)))
     else:data=pack(2,len(chunk),*(v for route,n,size,inplace,xs,want in chunk for v in (route,n,size,inplace,*xs)))
     expected=pack(*(v for route,n,size,inplace,xs,want in chunk for v in (C1,*want,C2)))
     check(base if isbase else engine,data,expected)
   print("STC_S225_ACCEPT",json.dumps({"family":fam,"original_cases":cases,"oracle_and_disjoint_canary":checks,"dispatch":len(routes),"inplace_cases":cases,"runtime_C":False,"exact_C_pointer_ABI":False,"baseline_layout":"identity-omitted compact combo","pclmul_hardware":"OPEN"}),flush=True)
  # Selected cold batch diagnostics only. Original warm ABI benchmarks remain open.
  rng=random.Random(225)
  for n in (255,32749,0xaaaaaaaaaaaaaaaa):
   for size in (1,16,64,256,4096):
    xs=[rng.getrandbits(64) for _ in range(size)];want=pack(C1,*(oracle(pows,n,x) for x in xs),C2)
    raw={}
    for v in range(7):
     route=select(189,v,n,size)
     if route==0:data=pack(1)+table+pack(n,size,0,*xs);path=base
     else:data=pack(2,1,route,n,size,0,*xs);path=engine
     raw[str(v)]=sample(path,data,want)
    print("STC_S225_RAW",json.dumps({"n":str(n),"size":size,"raw_ns":raw,"scope":"cold batch incl init/load and IO; subset"}),flush=True)
 else:raise AssertionError(lane)
