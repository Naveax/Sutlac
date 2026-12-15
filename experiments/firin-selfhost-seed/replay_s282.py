"""S282: trap-preserving native constant subtree compaction on S280 propagated CFG IR."""
import json,os,random,subprocess
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes,words
from replay_s242 import FROZEN,NAMES,fixture,words_for,sizes,clock_ir,call,stats,RIVALS
from replay_s240 import cpu
from replay_s269 import emit
from replay_s244 import oracle
M=(1<<64)-1
FAMILIES=["dep16","dep256","affine_sum","affine_bias","affine_multi","affine_cancel","cfg_loop","cfg_backedge","fib_compact","coupled_compact"]
def pipeline(p,cfg,live,raw,fold=None):
 first=passbytes(p,raw);assert len(first)==len(raw)
 if fold is not None:
  first=passbytes(fold,first)
  assert len(first)<=len(raw) and passbytes(fold,first)==first
 return first,passbytes(live,passbytes(cfg,first))
def generated(c,t,lane,p,fold,cfg,live):
 shard=int(lane.split("-")[1]);assert 0<=shard<15
 rng=random.Random(282000+shard);mode=shard%5;checks=negative=changed=shortened=before=after=0
 for j in range(20):
  u=rng.getrandbits(64);v=rng.getrandbits(64);count=1+j%13
  prefix=f"let a=input64\nlet b=input64\nlet base={u^v}\nlet k=base^{v}\nlet z=shl64(k,7)\nlet x=0\nlet y=0\nlet i=0\n"
  if mode==0:
   body="if a<b\nset x=a+k\nelse\nset x=b^k\nend\nwrite64 x\n"
   model=lambda a,b:pack((a+u)&M if a<b else b^u)
  elif mode==1:
   body=f"set x=a\nwhile i<{count}\nset x=(x^k)+b\nset i=i+1\nend\nwrite64 x\n"
   def model(a,b):
    for _ in range(count):a=((a^u)+b)&M
    return pack(a)
  elif mode==2:
   body="if a==0\nif b==0\nset x=k\nelse\nset x=b+k\nend\nelse\nset x=a\nend\nwrite64 x^k\n"
   model=lambda a,b:pack((u if b==0 else (b+u)&M)^u if a==0 else a^u)
  elif mode==3:
   body="if a<b\nset x=a\nelse\nset x=b\nend\nwrite64 x+z\n"
   model=lambda a,b:pack((min(a,b)+(u<<7))&M)
  else:
   body="if a==0\nset k=b\nend\nwrite64 k^z\n"
   model=lambda a,b:pack((b if a==0 else u)^((u<<7)&M))
  raw=parse(c,prefix+body+"exit 0\n")
  oldprop,old=pipeline(p,cfg,live,raw);prop,new=pipeline(p,cfg,live,raw,fold)
  assert len(prop)<len(oldprop) and len(new)<len(old),(shard,j)
  changed+=1;shortened+=len(new)<len(old);before+=len(old);after+=len(new)
  exes=[emit(c,t,key,ir)[0] for key,ir in (("orig",raw),("oldprop",oldprop),("old",old),("prop",prop),("new",new))]
  for x,y in [(0,0),(1,0),(M,M),(M,1),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(19)]]:
   data=pack(x,y);want=(0,model(x,y))
   for exe in exes:assert run(exe,data)==want,(mode,j,x,y);checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert all(run(exe,data)==run(exes[0],data) for exe in exes);negative+=1
 effects=[
 ("let a=input64\nlet x=0\nif a==0\nset x=(2+3)*(4+5)\nelse\nset x=a+(17%5)\nend\nwrite64 x\nexit 0\n",[(pack(0),(0,pack(45))),(pack(8),(0,pack(10)))]),
 ("let a=input64\nlet x=0\nwrite64 13\nset x=(2+3)%0\nwrite64 x\nexit 0\n",[(pack(0),(75,pack(13)))]),
 ("let a=input64\nlet x=0\nif (2+3)==5\nset x=a\nelse\nset x=input64\nend\nwrite64 x\nexit 0\n",[(pack(12),(0,pack(12)))]),
 ("let a=input64\nlet k=a+1\nlet x=0\nif a==0\nset x=k\nelse\nset x=k^a\nend\nwrite64 x\nexit 0\n",[(pack(0),(0,pack(1))),(pack(7),(0,pack(15))),(pack(M),(0,pack(M)))]),
 ("let a=input64\nlet k=1%0\nlet x=0\nif a==0\nset x=k\nend\nwrite64 x\nexit 0\n",[(pack(0),(75,b"")),(pack(1),(75,b""))]),
 ("let a=input64\nlet x=9\nif a==0\nset x=7\nend\nwrite64 x\nexit 0\n",[(pack(0),(0,pack(7))),(pack(1),(0,pack(9)))]),
 ("let a=input64\nlet x=1\nlet i=0\nwhile i<3\nwrite64 x\nset x=x+1\nset i=i+1\nend\nexit 0\n",[(pack(7),(0,pack(1,2,3)))]),
 ("let a=input64\nlet x=0\nwrite64 9\nset x=1%0\nset x=7\nwrite64 x\nexit 0\n",[(pack(1),(75,pack(9)))]),
 ("let a=input64\nlet x=0\nset x=input64\nset x=7\nwrite64 x\nwrite64 input64\nexit 0\n",[(pack(1,2,3),(0,pack(7,3)))]),
 ("let a=input64\nlet x=7\nlet y=0\nif a==0\nset x=9\nend\nset y=x\nwrite64 y\nexit 0\n",[(pack(0),(0,pack(9))),(pack(1),(0,pack(7)))])]
 for text,cases in effects:
  raw=parse(c,text);prop,new=pipeline(p,cfg,live,raw,fold)
  a,_=emit(c,t,"effect-original",raw);b,_=emit(c,t,"effect-prop",prop);d,_=emit(c,t,"effect-new",new)
  for data,want in cases:
   for exe in (a,b,d):assert run(exe,data)==want;checks+=1
  for data in (b"",pack(1),b"\x01"):
   assert run(a,data)==run(b,data)==run(d,data);negative+=1
 good=parse(c,"let a=input64\nlet x=0\nif a==0\nset x=7\nend\nwrite64 x\nexit 0\n")
 w=words(good);q=next(i for i in range(4,len(w),2) if w[i]==15)
 rejects=[b"",good[:-1],good+b"x",b"x"*65537,parse(c,"array a[2]\nlet i=input64\nwrite64 a[i]\nexit 0\n"),parse(c,"fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 for target in (0,1,w[3],M,(q-4)//2):
  v=w[:];v[q+1]=target;rejects.append(pack(*v))
 for raw in rejects:assert passbytes(fold,raw)==raw;negative+=1
 print("STC_S282_GENERATED_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"programs_changed":changed,"programs_shortened_over_cfg":shortened,"ir_before":before,"ir_after":after,"rule_sha256":sha(fold.read_bytes())}),flush=True)
def frozen(c,t,lane,p,fold,cfg,live):
 assert lane in FAMILIES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 original=fixture(lane).encode();candidate=source("s244_"+lane+".stc")
 raw=parse(c,original);prior=parse(c,candidate);oldprop,old=pipeline(p,cfg,live,prior);prop,new=pipeline(p,cfg,live,prior,fold)
 if new==old:
  print("STC_S282_UNCHANGED",json.dumps({"family":lane,"cpu":cpu(),"ir_sha256":sha(new),"prop_changed":prop!=oldprop,"benchmark":"SKIP_IDENTICAL_IR"}),flush=True);return
 irs={"original":raw,"historical":prior,"s280":old,"s282":new}
 ordinary={};paths={};meta={};inputs=None
 for k,ir in irs.items():
  a,img=emit(c,t,k+"-ordinary",ir);assert run(timer,ir)==(0,img);ordinary[k]=a
  marked,ninputs,_=clock_ir(ir)
  if inputs is None:inputs=ninputs
  assert ninputs==inputs
  st,b=run(timer,marked);assert st==0
  paths[k]=t/(k+"-timed");put(paths[k],b)
  meta[k]={"ir_sha256":sha(ir),"ir_bytes":len(ir),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b)}
 if meta["s282"]["elf_sha256"]==meta["s280"]["elf_sha256"] and meta["s282"]["clock_sha256"]==meta["s280"]["clock_sha256"]:
  print("STC_S282_UNCHANGED_ELF",json.dumps({"family":lane,"cpu":cpu(),"variants":meta,"benchmark":"SKIP_IDENTICAL_ELF"}),flush=True);return
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 first=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 corpus=first+final+[words_for(lane,n,rng) for n in (0,1,2,7,63,64,127,256,*[rng.randrange(1025) for _ in range(24)])]
 checks=0
 for w in corpus:
  data=pack(*w);want=pack(oracle(lane,w));assert len(w)==inputs
  for k in ordinary:
   assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(lane,k,w);checks+=2
 for n in (M,1<<63,1<<32,*[rng.getrandbits(64) for _ in range(32)]):
  w=words_for(lane,n,rng);data=pack(*w);want=pack(oracle(lane,w))
  for k in ("historical","s280","s282"):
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
 print("STC_S282_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_blob":gitblob(original),"candidate_blob":gitblob(candidate),"rule_sha256":sha(fold.read_bytes()),"variants":meta,"propagated":prop!=prior,"changed":new!=prior,"elf_changed":meta["s282"]["elf_sha256"]!=meta["s280"]["elf_sha256"]}),flush=True)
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
  print("STC_S282_SCORE",json.dumps({"family":lane,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S282_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"profiles":3,"raw":raw_count,"changed":new!=prior,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 p=make(c,t,"cfg-const-pass",source("rewrite_s280_cfg_const_expr.stc"))
 fold=make(c,t,"cfg-fold-expr",source("rewrite_s282_cfg_fold_expr.stc"))
 cfg=make(c,t,"cfg-fold-pass",source("rewrite_s274_cfg.stc"))
 live=make(c,t,"cfg-live-pass",source("rewrite_s275_liveness.stc"))
 if lane.startswith("prop-"):generated(c,t,lane,p,fold,cfg,live)
 else:frozen(c,t,lane,p,fold,cfg,live)
