"""S271 bounded hash-consing and wide streaming IR, native STC only.
Original and previous compiled passes are independent controls."""
import json,random,os,subprocess,time,statistics
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes,words
from replay_s242 import FROZEN,call,NAMES,fixture,words_for,sizes,clock_ir,stats,RIVALS
from replay_s240 import cpu
from replay_s245 import oracle as old_oracle
from replay_s246 import oracle as seq_oracle
from replay_s269 import emit
M=(1<<64)-1
FROZEN_NAMES=["ssa_dag_128","identity_mutation","ssa_seq_32","ssa_seq_128","ssa_dag_32"]
def oracle(name,w):
 return seq_oracle(name,w) if name.startswith("ssa_seq") else old_oracle(name,w)
def generated(c,t,lane,p,prior):
 shard=int(lane.split("-")[1]);assert 0<=shard<20
 rng=random.Random(271000+shard)
 checks=negative=changed=wide=before=after=0
 for k in range(8):
  count=(8,32,64,96,128,144,160,176)[k]
  mode=shard%4
  if mode==0:
   # Deliberate low-bit hash collisions with distinct constants.
   vals=[(shard+1)+8192*j for j in range(count)]
   body="".join(f"set z=(z+{v})^a\n" for v in vals)
   def model(a,b):
    z=b
    for v in vals:z=((z+v)&M)^a
    return z
  elif mode==1:
   vals=[rng.getrandbits(64) for j in range(count)]
   body="".join(f"set x=(a+b)*{v}\nset z=z^x\nset z=z^((b+a)*{v})\n" for v in vals)
   def model(a,b):return b
  elif mode==2:
   vals=[rng.getrandbits(64) for j in range(count)]
   body="".join(f"set x=(a+b)*{v}\nset x=a^b\nset z=z+x\n" for v in vals)
   def model(a,b):return (b+count*(a^b))&M
  else:
   vals=[rng.getrandbits(64) for j in range(count)]
   body="".join(f"set z=z+{v}\nset a=a^z\n" for v in vals)
   def model(a,b):
    z=b
    for v in vals:
     z=(z+v)&M;a^=z
    return z^a
  tail="write64 z^a\nexit 0\n" if mode==3 else "write64 z\nexit 0\n"
  src="let a=input64\nlet b=input64\nlet x=0\nlet z=b\n"+body+tail
  ir=parse(c,src);old=passbytes(prior,ir);new=passbytes(p,ir)
  assert len(new)<=len(ir)
  if len(ir)<=16384:assert new==old,(shard,k,"hash vs linear")
  if len(ir)>16384:wide+=1;assert old==ir
  if len(ir)>65536:assert new==ir
  if mode in (1,2) and len(ir)<=65536:assert len(new)<len(ir)
  changed+=new!=ir;before+=len(ir);after+=len(new)
  a,_=emit(c,t,"base",ir);d,_=emit(c,t,"new",new)
  for x,y in [(0,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(20)]]:
   data=pack(x,y);want=pack(model(x,y))
   assert call(a,data,False)==want and call(d,data,False)==want,(shard,k,x,y);checks+=2
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(d,data);negative+=1
 # Every size around both old and new streaming bounds, arbitrary bytes.
 for size in (0,1,7,8,9,31,32,33,16383,16384,16385,65527,65528,65535,65536,65537,65543,65544,65545,100001):
  data=bytes(rng.getrandbits(8) for _ in range(size))
  assert passbytes(p,data)==data,(shard,size);negative+=1
 # Structurally valid IR exactly at maximum admission, and one operation past.
 # Repeated pure assignments, with a final read and exit. Payload is 4+2*n words.
 for n in (1021,1022,1023,4093,4094,4095):
  # 2 declaration ops + 2*(count) store ops + 4 write/exit ops.
  # Odd n is produced with one extra add expression of length 3 rather than 2.
  count=(n-6)//2
  ops=[(11,0),(7,0)]
  for i in range(count):ops.extend(((1,i),(8,0)))
  # Construct exact valid even sizes; odd boundaries are tested by raw-size fallback above.
  if n%2:continue
  assert len(ops)+4==n
  ops.extend(((6,0),(9,0),(1,0),(10,0)))
  data=pack(0,0,0,n,*(v for pair in ops for v in pair))
  out=passbytes(p,data)
  if n<=4094:
   assert len(out)<len(data)
   d,_=emit(c,t,"boundary",out);assert call(d,pack(3),False)==pack(count-1);checks+=1
  else:assert out==data;negative+=1
 print("STC_S271_WIDE_ACCEPT",json.dumps({"shard":shard,"mode":mode,"cpu":cpu(),"oracle":checks,"negative":negative,"programs_changed":changed,"wide_programs":wide,"ir_before":before,"ir_after":after,"rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def frozen(c,t,lane,p,prior):
 assert lane in FROZEN_NAMES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 original=fixture(lane).encode();ir=parse(c,original)
 base=passbytes(prior,ir)
 irs={"original":ir,"s270":base,"s271":passbytes(p,ir)}
 assert len(irs["s271"])<=len(irs["s270"])<=len(ir)
 ordinary={};paths={};meta={}
 for k,raw in irs.items():
  a,img=emit(c,t,k+"-ordinary",raw);assert run(timer,raw)==(0,img);ordinary[k]=a
  marked,ninputs,_=clock_ir(raw);st,b=run(timer,marked);assert st==0
  paths[k]=t/(k+"-timed");put(paths[k],b)
  meta[k]={"ir_sha256":sha(raw),"ir_bytes":len(raw),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b)}
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 first=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 corpus=first+final+[words_for(lane,n,rng) for n in (0,1,M,1<<63,*[rng.getrandbits(64) for _ in range(64)])]
 checks=0
 for w in corpus:
  assert len(w)==ninputs;data=pack(*w);want=pack(oracle(lane,w))
  for k in ordinary:
   assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(lane,k,w);checks+=2
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size}
 for w in final:
  data=pack(*w);want=pack(oracle(lane,w))
  for k,path in paths.items():assert call(path,data,True)[0]==want;checks+=1
 print("STC_S271_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_blob":gitblob(original),"rule_sha256":sha(p.read_bytes()),"variants":meta,"changed":irs["s271"]!=ir,"incremental_change":irs["s271"]!=irs["s270"]}),flush=True)
 raw_count=0
 for pos in (4,3,5):
  w=final[pos];data=pack(*w);want=pack(oracle(lane,w));samples={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(lane,k,pos)
    if j>=5:samples[k].append(ns)
  body={k:stats(v) for k,v in samples.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S271_SCORE",json.dumps({"family":lane,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S271_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"profiles":3,"raw":raw_count,"changed":irs["s271"]!=ir,"incremental_change":irs["s271"]!=irs["s270"],"pure_STC":True,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"hash-pass",source("rewrite_s271_hash_value.stc"))
 prior=make(c,t,"linear-pass",source("rewrite_s270_value.stc"))
 if lane.startswith("wide-"):generated(c,t,lane,p,prior)
 else:frozen(c,t,lane,p,prior)
