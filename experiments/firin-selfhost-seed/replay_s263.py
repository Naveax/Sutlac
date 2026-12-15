"""S263 fifty distinct lanes: 25 named tasks x GCC/Clang. No prior successful job is replayed.
Native permuted immutable initializer pass, separate CLI route, new pure-STC GF2 nibble multiply.
"""
import json,random,struct,subprocess,os,shutil
from test_stc_lea_muladd import ROOT,source,put,parser,run,compile_stc,pack
from replay_s233 import execute,M
from replay_s238 import sha
from replay_s240 import cpu,emit_block,ORIGINAL_AFFINITY
from replay_s246_generic import parse,make,passbytes,words
from replay_s260 import build,static_ir,check_elf,lower
from replay_s259 import candidate,historical
from replay_s258 import build_rule
from replay_s256 import block_for
from replay_s247 import build_even
from replay_s250 import build_ssa
from replay_s242 import split,clock_ir,call,stats,FROZEN,RIVALS
PIN="926e8af085df37ca9655bcb9c5415eef51117958d258cd2829c01275b9d1f7b5"
def components(c,t):
 opt=make(c,t,"constpass",source("rewrite_s263_permuted_const.stc"))
 em=build(c,t);assert sha(em.read_bytes())==PIN
 return opt,em
def fixture(rng,n,maximum=24):
 names=[f"a{j}" for j in range(n)]
 vals=[[rng.getrandbits(64) for _ in range(rng.randrange(2,maximum+1))] for name in names]
 prefix="".join(f"array {name}[{len(v)}]\n" for name,v in zip(names,vals))+"let i=input64\nlet x=0\n"
 order=list(range(n));rng.shuffle(order)
 init=""
 for k in order:
  indices=list(range(len(vals[k])));rng.shuffle(indices)
  if indices==list(range(len(indices))):indices.reverse()
  init+="".join(f"set {names[k]}[{j}]={vals[k][j]}\n" for j in indices)
 body="if i==0\nset x=19\nelse\nset x=23\nend\n"+"".join(f"set x=x^{name}[i%{len(v)}]\n" for name,v in zip(names,vals))+"write64 x\nexit 0\n"
 return prefix,init,body,vals
def expected(vals,i):
 z=19 if i==0 else 23
 for v in vals:z^=v[i%len(v)]
 return pack(z)
def permutation(c,t,shard):
 opt,em=components(c,t);rng=random.Random(263000+shard);checks=rejects=0
 for j in range(24):
  n=2+(shard*24+j)%15
  pre,init,body,vals=fixture(rng,n)
  raw=parse(c,pre+init+body);new=passbytes(opt,raw)
  assert new!=raw and new==static_ir(parse(c,pre+body),dict(enumerate(vals))) and passbytes(opt,new)==new
  st,e=run(em,new);assert st==0;check_elf(e,[v for row in vals for v in row]);out=t/"after";put(out,e)
  st,e0=run(c/"emitter",raw);assert st==0;before=t/"before";put(before,e0)
  for i in (0,1,63,M,*[rng.getrandbits(64) for _ in range(8)]):
   for exe in (out,before):execute(exe,pack(i),expected(vals,i));checks+=1
  for k in (0,n-1):
   v=parse(c,pre+init+f"set a{k}[0]=99\n"+body);assert passbytes(opt,v)==v;rejects+=1
 print("STC_S263_ACCEPT",json.dumps({"lane":"permutation","shard":shard,"cpu":cpu(),"oracle":checks,"programs":24,"negative":rejects,"pass_sha256":sha(opt.read_bytes())}),flush=True)
def edge(c,t,shard):
 opt,em=components(c,t);rng=random.Random(263100+shard);checks=rejects=0
 for j in range(40):
  size=2+j+shard
  vals=[rng.getrandbits(64) for _ in range(size)]
  pre=f"array a[{size}]\nlet i=input64\n";body="write64 a[i]\nexit 0\n"
  indices=list(range(size));rng.shuffle(indices)
  if indices==list(range(size)):indices.reverse()
  init="".join(f"set a[{k}]={vals[k]}\n" for k in indices)
  raw=parse(c,pre+init+body)
  if shard==0:
   # A duplicate index and a missing index cannot be mistaken for complete coverage.
   bad=indices[:];bad[-1]=bad[0]
   v=parse(c,pre+"".join(f"set a[{k}]={vals[k]}\n" for k in bad)+body)
   assert passbytes(opt,v)==v;rejects+=1
  elif shard==1:
   v=parse(c,pre+"if i==0\n"+init+"end\n"+body);assert passbytes(opt,v)==v;rejects+=1
   v=parse(c,pre+"write64 a[0]\n"+init+body);assert passbytes(opt,v)==v;rejects+=1
  elif shard==2:
   pref,base,ops=split(raw);assert base==0
   for target in (0,2,4,M):
    o=ops[:-2]+[(16,target)]+ops[-2:];v=pack(*pref,0,len(o),*(x for pair in o for x in pair))
    assert passbytes(opt,v)==v;rejects+=1
  elif shard==3:
   for v in (raw[:-1],raw+b"x",pack(1,M,0,0,1,10,0),pack(M),b"x"*131073):
    assert passbytes(opt,v)==v;rejects+=1
  else:
   # Valid permuted table, out-of-bounds reads remain status76 including unsigned extremes.
   new=passbytes(opt,raw);assert new==static_ir(parse(c,pre+body),{0:vals})
   st,e=run(em,new);assert st==0;q=t/"bounds";put(q,e)
   for i in (0,size-1):execute(q,pack(i),pack(vals[i]));checks+=1
   for i in (size,M,1<<63):assert run(q,pack(i))==(76,b"");rejects+=1
 print("STC_S263_ACCEPT",json.dumps({"lane":"edge","shard":shard,"cpu":cpu(),"oracle":checks,"negative":rejects}),flush=True)
def cli(c,t,pows,oracle,shard):
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 build_rule(c,bundle);block=block_for(t,0,1);gf=emit_block(c,t,"gf2",block);shutil.copy2(gf,bundle/"gf2emitter")
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"));build_even(c,bundle);build_ssa(c,bundle)
 opt,em=components(c,bundle);em.rename(bundle/"constemitter")
 names=("lexer","parser","gf2","ssa","straight","even","emitter","gf2emitter","constpass","constemitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 src=t/"source with spaces.stc";out=t/"native output";drv=ROOT/"sutlac-opt-s263.sh"
 def cmd(digest=pin):return ["/bin/bash",drv,bundle,src,out,digest]
 def comp(status=0,digest=pin):
  q=subprocess.run(cmd(digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and out.stat().st_mode&0o777==0o700
 rng=random.Random(263200+shard);checks=neg=0
 for j in range(4):
  pre,init,body,vals=fixture(rng,2+shard*2+j)
  src.write_text(pre+init+body);out.unlink(missing_ok=True);comp()
  check_elf(out.read_bytes(),[v for row in vals for v in row])
  for i in (0,1,M):execute(out,pack(i),expected(vals,i));checks+=1
  # A later mutation must route to ordinary emitter, not a partially hoisted result.
  text=pre+init+"set a0[0]=17\n"+body
  src.write_text(text);out.unlink();comp();vals[0][0]=17
  for i in (0,M):execute(out,pack(i),expected(vals,i));checks+=1
 if shard==4:
  out.unlink();comp(65,"0"*64);assert not out.exists();neg+=1
  f=bundle/"constpass";old=f.read_bytes();f.write_bytes(old+b"x");comp(65);assert not out.exists();f.write_bytes(old);neg+=1
  out.write_bytes(b"keep");comp(73);assert out.read_bytes()==b"keep";out.unlink();neg+=1
  a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  a.communicate(timeout=120);b.communicate(timeout=120);assert sorted([a.returncode,b.returncode])==[0,73];neg+=1
 print("STC_S263_ACCEPT",json.dumps({"lane":"cli","shard":shard,"cpu":cpu(),"oracle":checks,"negative":neg,"manifest_sha256":pin,"python_at_compile_time":False}),flush=True)
def kernel(c,t,pows,oracle,shard):
 em=build(c,t);rng=random.Random(263300);rows=historical(rng)[shard::5]
 rows.extend((rng.getrandbits(64),0,rng.getrandbits(64)) for _ in range(64))
 checks=0
 for rad in (3,4):
  ir,vals=lower(c,source(f"gf2_s263_r{rad}.stc"));st,e=run(em,ir);assert st==0;check_elf(e,vals)
  q=t/f"kernel{rad}";put(q,e)
  for n,i,x in rows:execute(q,pack(n,i,x),pack(oracle(pows,max(0,n-i),x)));checks+=1
 print("STC_S263_ACCEPT",json.dumps({"lane":"kernel","shard":shard,"cpu":cpu(),"oracle":checks,"variants":2,"pure_STC":True}),flush=True)
def frozen(c,t,pows,oracle,shard):
 orig=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(ORIGINAL_AFFINITY)})
 try:
  em=build(c,t);timer=build(c,t,True);ordinary={};paths={}
  for rad in (3,4):
   for version,src in (("control",candidate(rad,0)),("new",source(f"gf2_s263_r{rad}.stc"))):
    name=f"r{rad}-{version}"
    ir,vals=lower(c,src);st,img=run(em,ir);assert st==0;check_elf(img,vals)
    path=t/(name+"-ordinary");put(path,img);ordinary[name]=path
    timed,vals=lower(c,src,True);st,img2=run(timer,timed);assert st==0;check_elf(img2,vals)
    path=t/(name+"-timed");put(path,img2);paths[name]=path
    print("STC_S263_PIN",json.dumps({"name":name,"ordinary":sha(img),"body":sha(img2),"static_data":True}),flush=True)
  from test_v108 import apply,compose
  def inv(x):
   for k in (17,34):x^=(x<<k)&M
   for k in (7,14,28,56):x^=x>>k
   for k in (13,26,52):x^=(x<<k)&M
   return x
  back=[[inv(1<<i) for i in range(64)]]
  for _ in range(63):back.append(compose(back[-1],back[-1]))
  for a,b in zip(pows,back):
   for j in range(64):assert apply(a,b[j])==1<<j
  cc="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <stdint.h>\n";rs=""
  for name,table in (("FWD",pows),("INV",back)):
   cc+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
   rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
  cp=t/"gf2.c";rp=t/"gf2.rs";cp.write_text(cc+(FROZEN/"gf2_ref.c").read_text());rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
  meta={}
  for k in RIVALS:
   exe=t/("rival-"+k)
   if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"-o",exe]
   else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",cp,"-o",exe]
   subprocess.run(cmd,check=True,capture_output=True,timeout=120);paths[k]=exe
   meta[k]={"argv":list(map(str,cmd)),"sha256":sha(exe.read_bytes()),"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
  frozen=ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json";rows=json.loads(frozen.read_text())["rows"];assert len(rows)==15
  print("STC_S263_RIVALS",json.dumps({"cpu":cpu(),"meta":meta,"frozen_sha256":sha(frozen.read_bytes()),"c_sha256":sha(cp.read_bytes()),"rust_sha256":sha(rp.read_bytes()),"scope":"cold kernel raw clock, pure STC emitter static RX data, no runtime stores, IO excluded"}),flush=True)
  rng=random.Random(110110)
  for row in rows[shard::5]:
   data=bytes.fromhex(row["input"]);n,i,x=struct.unpack("<3Q",data);want=pack(oracle(pows,max(0,n-i),x));assert want.hex()==row["checksum"]
   for path in ordinary.values():assert call(path,data,False)==want
   raw={k:[] for k in paths}
   for j in range(106):
    order=list(paths);rng.shuffle(order)
    for k in order:
     got,ns=call(paths[k],data,True);assert got==want
     if j>=5:raw[k].append(ns)
   body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
   scores={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
   print("STC_S263_SCORE",json.dumps({"cpu":cpu(),"n":str(n),"input_sha256":sha(data),"body":body,"fastest":fast,"ratios":scores,"fivefold":{k:v>=5 for k,v in scores.items()}}),flush=True)
  print("STC_S263_ACCEPT",json.dumps({"lane":"frozen","cpu":cpu(),"shard":shard,"oracle":12,"profiles":3,"raw":3*9*101,"runtime_C":False,"optional_ISA":False,"pure_STC":True,"static_data":True,"runtime_init":False}),flush=True)
 finally:os.sched_setaffinity(0,orig)
def run_lane(lane,c,t,pows,oracle):
 group,shard=lane.rsplit("-",1);shard=int(shard);assert 0<=shard<5
 if group=="permutation":permutation(c,t,shard)
 elif group=="edge":edge(c,t,shard)
 elif group=="cli":cli(c,t,pows,oracle,shard)
 elif group=="kernel":kernel(c,t,pows,oracle,shard)
 elif group=="frozen":frozen(c,t,pows,oracle,shard)
 else:raise AssertionError(lane)
