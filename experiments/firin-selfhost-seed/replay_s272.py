"""S272 same-width native value-table controls and opt-in driver integration.
Hash pass wall time includes process launch and IR input/output, not kernel execution.
All three variants must emit exactly identical bytes for the same IR."""
import json,os,random,subprocess,time,shutil
from test_stc_lea_muladd import ROOT,source,put,pack,run
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes
from replay_s242 import FROZEN,call,stats,fixture as frozen_fixture,words_for
from replay_s240 import cpu,emit_block
from replay_s269 import emit
from replay_s258 import build_rule
from replay_s256 import block_for
from replay_s247 import build_even
from replay_s250 import build_ssa
from replay_s264 import components,fixture,expected
from replay_s260 import check_elf
from replay_s245 import oracle as classical_oracle
M=(1<<64)-1
def payload(ops):
 return pack(0,0,0,len(ops),*(v for pair in ops for v in pair))
def workload(mode,count,rng,shard):
 ops=[(11,0),(7,0),(11,0),(7,1),(1,0),(7,2),(6,1),(7,3)]
 vals=[(shard+1)+8192*j if mode==0 else rng.getrandbits(64) for j in range(count)]
 for v in vals:
  if mode==0:
   ops.extend(((6,3),(1,v),(2,0),(6,0),(5,0),(8,3)))
  elif mode==1:
   ops.extend(((6,0),(6,1),(2,0),(1,v),(4,0),(8,2),(6,3),(6,2),(5,0),(8,3),(6,3),(6,1),(6,0),(2,0),(1,v),(4,0),(5,0),(8,3)))
  elif mode==2:
   ops.extend(((1,v),(8,2),(6,0),(6,1),(5,0),(8,2),(6,3),(6,2),(2,0),(8,3)))
  elif mode==3:
   ops.extend(((6,3),(1,v),(2,0),(8,3),(6,0),(6,3),(5,0),(8,0)))
  else:
   ops.extend(((6,3),(6,0),(2,0),(1,v),(4,0),(8,2),(6,2),(6,1),(5,0),(8,3)))
 ops.extend(((6,3),(9,0),(1,0),(10,0)))
 assert len(ops)<=4094
 def model(a,b):
  z=b
  for v in vals:
   if mode==0:z=((z+v)&M)^a
   elif mode==1:pass
   elif mode==2:z=(z+(a^b))&M
   elif mode==3:z=(z+v)&M;a^=z
   else:z=(((z+a)*v)&M)^b
  return z
 return payload(ops),model,len(ops)
def bench(c,t,lane,p):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(272000+shard);mode=shard%5
 paths={"linear":make(c,t,"linear-wide",source("rewrite_s272_linear_wide.stc")),"s271":make(c,t,"linear-probe",source("rewrite_s271_hash_value.stc")),"s272":p}
 checks=neg=raw_count=0
 for count in (8,32,128,192):
  raw,model,nops=workload(mode,count,rng,shard)
  outputs={k:passbytes(exe,raw) for k,exe in paths.items()}
  assert outputs["linear"]==outputs["s271"]==outputs["s272"],(shard,count)
  new=outputs["s272"]
  a,img=emit(c,t,"original",raw);b,img2=emit(c,t,"optimized",new)
  for x,y in [(0,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(28)]]:
   data=pack(x,y);want=pack(model(x,y))
   assert call(a,data,False)==want and call(b,data,False)==want;checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data);neg+=1
  samples={k:[] for k in paths}
  for r in range(36):
   order=list(paths);rng.shuffle(order)
   for k in order:
    start=time.perf_counter_ns();out=passbytes(paths[k],raw);elapsed=time.perf_counter_ns()-start
    assert out==new
    if r>=5:samples[k].append(elapsed)
  body={k:stats(v) for k,v in samples.items()}
  print("STC_S272_PASS_SCORE",json.dumps({"shard":shard,"mode":mode,"count":count,"ops":nops,"cpu":cpu(),"scope":"cold native optimizer process including IR input/output","ir_sha256":sha(raw),"optimized_ir_sha256":sha(new),"input_bytes":len(raw),"output_bytes":len(new),"original_elf_bytes":len(img),"optimized_elf_bytes":len(img2),"body":body,"linear_over_s271":body["linear"]["median_ns"]/body["s271"]["median_ns"],"s271_over_s272":body["s271"]["median_ns"]/body["s272"]["median_ns"]}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 # Valid 4094-op maximum and valid 4096-op over-limit case.
 for n in (4094,4096):
  count=(n-6)//2;ops=[(11,0),(7,0)]
  for j in range(count):ops.extend(((1,j),(8,0)))
  ops.extend(((6,0),(9,0),(1,0),(10,0)))
  assert len(ops)==n;data=payload(ops)
  out=[passbytes(exe,data) for exe in paths.values()]
  assert out[0]==out[1]==out[2]
  if n==4094:
   assert len(out[0])<len(data);q,_=emit(c,t,"boundary",out[0]);assert call(q,pack(3),False)==pack(count-1);checks+=1
  else:assert out[0]==data;neg+=1
 for length in (0,1,7,31,65535,65536,65537,65544,100001):
  data=bytes(rng.getrandbits(8) for _ in range(length))
  for exe in paths.values():assert passbytes(exe,data)==data;neg+=1
 print("STC_S272_PASS_ACCEPT",json.dumps({"shard":shard,"mode":mode,"cpu":cpu(),"oracle":checks,"negative":neg,"raw":raw_count,"profiles":4,"pins":{k:sha(v.read_bytes()) for k,v in paths.items()},"runtime_C":False,"default_pipeline":"OPEN"}),flush=True)
def cli(c,t,lane,p,pows,gf2_oracle):
 shard=int(lane.split("-")[1]);assert 0<=shard<5
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 build_rule(c,bundle);block=block_for(t,0,1);gf=emit_block(c,t,"gf2",block);shutil.copy2(gf,bundle/"gf2emitter")
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"));build_even(c,bundle);build_ssa(c,bundle)
 opt,em=components(c,bundle);em.rename(bundle/"constemitter")
 shutil.copy2(p,bundle/"valuepass")
 names=("lexer","parser","gf2","ssa","straight","even","emitter","gf2emitter","constpass","constemitter","valuepass")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 src=t/"source with spaces.stc";out=t/"native output";drv=ROOT/"sutlac-opt-s272.sh"
 def cmd(digest=pin):return ["/bin/bash",drv,bundle,src,out,digest]
 def comp(status=0,digest=pin):
  q=subprocess.run(cmd(digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and out.stat().st_mode&0o777==0o700
 def publish(text):
  src.write_bytes(text if isinstance(text,bytes) else text.encode());out.unlink(missing_ok=True);comp()
 def ordinary_expected(text):
  ir=parse(c,text);assert passbytes(bundle/"gf2",ir)==ir and passbytes(bundle/"constpass",ir)==ir
  raw=ir
  for k in ("ssa","straight","even","valuepass"):raw=passbytes(bundle/k,raw)
  st,img=run(c/"emitter",raw);assert st==0
  assert out.read_bytes()==img
  return ir,raw
 rng=random.Random(272100+shard);checks=neg=changed=0
 if shard==0:
  for j in range(12):
   k=rng.getrandbits(64)
   text=f"let a=input64\nlet b=input64\nlet x=0\nlet y=0\nset x=(a+b)*{k}\nset y=(b+a)*{k}\nwrite64 x^y\nexit 0\n"
   publish(text);ir,raw=ordinary_expected(text);assert len(raw)<len(ir);changed+=1
   for _ in range(12):assert run(out,pack(rng.getrandbits(64),rng.getrandbits(64)))==(0,pack(0));checks+=1
 elif shard==1:
  for name in ("ssa_dag_1","ssa_dag_8","ssa_dag_32","ssa_dag_128","identity_mutation"):
   text=frozen_fixture(name);publish(text);ir,raw=ordinary_expected(text);changed+=raw!=ir
   if name in ("ssa_dag_8","ssa_dag_32","ssa_dag_128"):assert len(raw)<len(ir)
   for n in (0,1,M,1<<63,*[rng.getrandbits(64) for _ in range(8)]):
    w=words_for(name,n,rng);assert call(out,pack(*w),False)==pack(classical_oracle(name,w));checks+=1
 elif shard==2:
  for j in range(6):
   pre,init,body,vals=fixture(rng,2+j)
   publish(pre+init+body);check_elf(out.read_bytes(),[v for row in vals for v in row])
   for i in (0,1,M):assert run(out,pack(i))==(0,expected(vals,i));checks+=1
   text=pre+init+"set a0[0]=17\n"+body;publish(text);ordinary_expected(text);vals[0][0]=17
   for i in (0,M):assert run(out,pack(i))==(0,expected(vals,i));checks+=1
  text="array a[2]\nlet i=input64\nset a[0]=1\nwrite64 a[i]\nexit 0\n";publish(text);ordinary_expected(text)
  for i in (2,M,1<<63):assert run(out,pack(i))==(76,b"");neg+=1
 elif shard==3:
  from test_v108 import source as gfsource
  from replay_s246_generic import loop,model
  for multi in (False,True):
   publish(gfsource(multi));assert out.read_bytes().count(block)==1
   for n in (0,1,257,32749,M):
    for i in (0,n,M):
     x=rng.getrandbits(64);want=pack(gf2_oracle(pows,max(0,n-i),x))
     if multi:want+=pack(max(n,i))
     assert run(out,pack(n,i,x))==(0,want);checks+=1
  text=loop(38);publish(text);ordinary_expected(text);assert run(out,pack(M,17))==(0,pack(model(M,17,38)));checks+=1
 else:
  text="let a=input64\nlet b=0\nset b=input64*0\nset b=7\nwrite64 b\nwrite64 input64\nexit 0\n"
  publish(text);ordinary_expected(text);base,_=emit(c,t,"io-control",parse(c,text))
  for data in (b"",pack(1),pack(1,2),pack(1,2,3),pack(M,0,M)):
   assert run(out,data)==run(base,data);checks+=1
  out.unlink();comp(65,"0"*64);assert not out.exists();neg+=1
  f=bundle/"valuepass";saved=f.read_bytes();f.write_bytes(saved+b"x");comp(65);assert not out.exists();f.write_bytes(saved);neg+=1
  f.rename(bundle/"missing");comp(66);assert not out.exists();(bundle/"missing").rename(f);neg+=1
  out.write_bytes(b"keep");comp(73);assert out.read_bytes()==b"keep";out.unlink();neg+=1
  a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  a.communicate(timeout=120);b.communicate(timeout=120);assert sorted([a.returncode,b.returncode])==[0,73];ordinary_expected(text);neg+=1
  assert not list(t.glob(".sutlac-bootstrap.*"))
 print("STC_S272_CLI_ACCEPT",json.dumps({"shard":shard,"cpu":cpu(),"oracle":checks,"negative":neg,"changed":changed,"manifest_sha256":pin,"valuepass_sha256":sha(p.read_bytes()),"python_at_compile_time":False,"experimental_GF2_opcode_separate":True,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"mixed-hash-pass",source("rewrite_s272_mixed_value.stc"))
 if lane.startswith("pass-"):bench(c,t,lane,p)
 else:cli(c,t,lane,p,pows,gf2_oracle)
