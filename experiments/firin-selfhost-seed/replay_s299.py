"""S299 classical generated sources, native STC and unchanged rival corpus."""
import json,os,random,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
from generate_s299 import PACKS,config,candidate,baseline,oracle,M,cap,bounded_oracle
def compile_pair(c,t,p,index):
 f,w,mode=config(p,index)
 timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 sources={"original":fixture(f).encode(),"scalar":baseline(f),"candidate":candidate(p,index)}
 ordinary={};paths={};meta={};inputs=None
 for k,src in sources.items():
  st,ir=parser(c,src);assert st==0,(p,index,f,k,"parser",st)
  st,img=run(c/"emitter",ir);assert st==0 and run(timer,ir)==(0,img)
  marked,ni,_=clock_ir(ir)
  if inputs is None:inputs=ni
  assert ni==inputs
  st,timed=run(timer,marked);assert st==0
  ordinary[k]=t/(k+"-ordinary");put(ordinary[k],img)
  paths[k]=t/(k+"-timed");put(paths[k],timed)
  meta[k]={"source_blob":gitblob(src),"ir_sha256":sha(ir),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(timed)}
 assert meta["candidate"]["source_blob"]!=meta["scalar"]["source_blob"]
 return f,w,mode,ordinary,paths,meta,inputs
def check(f,ordinary,paths,rows,inputs):
 checks=negative=0
 for row in rows:
  data=pack(*row);assert len(row)==inputs;want=pack(oracle(f,row))
  for k,exe in ordinary.items():assert call(exe,data,False)==want,(f,k,row);checks+=1
  for k,exe in paths.items():assert call(exe,data,True)[0]==want,(f,k,row);checks+=1
 bad=[b"",b"\x01"]
 if inputs>1:bad+=[pack(1)]
 if f.startswith(("hash","reuse")):
  bound=16 if f.startswith("hash") else 4096
  bad += [pack(n,k,7) for n in (0,1,17) for k in (bound,M,1<<63)]
 if f.startswith("mod_runtime"):bad += [pack(n,7,0) for n in (1,3,17)]
 for data in bad:
  want=run(ordinary["original"],data);assert want[0]!=0,(f,data,want)
  for exe in ordinary.values():assert run(exe,data)==want,(f,data,want);negative+=1
 return checks,negative
def regression(c,t,p,index,gate=False):
 f,w,mode,ordinary,paths,meta,inputs=compile_pair(c,t,p,index)
 rng=random.Random(293000+p*1000+index+(1000000 if gate else 0))
 ns={0,1,2,w-1,w,w+1,2*w-1,2*w,2*w+1,63,64,65,127,128,129,255,256,257}
 rows=[words_for(f,n,rng) for n in sorted(ns)]
 for n in (0,1,w-1,w,w+1,2*w+1,63,127):
  for v in (0,1,M,1<<63):
   a=words_for(f,n,rng)
   for j in range(1,len(a)):a[j]=v
   if f.startswith("hash"):a[1]%=16
   if f.startswith("reuse"):a[1]%=4096
   if f.startswith("mod_runtime"):a[2]=v or 1
   rows.append(a)
 rows += [words_for(f,rng.randrange(513),rng) for _ in range(64)]
 checks,negative=check(f,ordinary,paths,rows,inputs)
 wide=0
 for n in (M,M-1,M-2,M-12,1<<63,(1<<63)+1,cap(f)-1,cap(f),cap(f)+1):
  for a in (0,1,M,1<<63,rng.getrandbits(64)):
   data=pack(n,a);want=pack(bounded_oracle(f,n,a))
   assert call(ordinary["candidate"],data,False)==want,(f,n,a)
   assert call(paths["candidate"],data,True)[0]==want,(f,n,a)
   wide+=2
 print("STC_S299_REGRESSION",json.dumps({"package":p,"index":index,"family":f,"width":w,"mode":mode,"gate":gate,"cpu":cpu(),"oracle":checks,"negative":negative,"unique_inputs":len({pack(*v) for v in rows}),"wide_candidate_oracle":wide,"variants":meta}),flush=True)
def performance(c,t,p,index):
 f,w,mode,ordinary,paths,meta,inputs=compile_pair(c,t,p,index)
 idx=NAMES.index(f);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rng=random.Random(35035+idx);tr,ho,fin=sizes(f)
 prior=[words_for(f,n,rng) for n in (*tr,*ho)];final=[words_for(f,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in prior+final})==12
 checks,negative=check(f,ordinary,paths,prior+final,inputs)
 changed=meta["candidate"]["elf_sha256"]!=meta["scalar"]["elf_sha256"]
 print("STC_S299_FAMILY",json.dumps({"package":p,"index":index,"family":f,"width":w,"mode":mode,"cpu":cpu(),"variants":meta,"changed_elf":changed,"fixture_blob":gitblob((FROZEN/"fixtures.py").read_bytes()),"reference_c_blob":gitblob((FROZEN/"reference.c").read_bytes()),"reference_rs_blob":gitblob((FROZEN/"reference.rs").read_bytes()),"scope":"frozen body; I/O excluded"}),flush=True)
 if not changed:
  print("STC_S299_UNCHANGED",json.dumps({"package":p,"index":index,"oracle":checks,"negative":negative,"raw":0}),flush=True);return
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
 print("STC_S299_RIVALS",json.dumps({"package":p,"index":index,"cpu":cpu(),"rivals":{k:meta[k] for k in RIVALS}}),flush=True)
 for row in final:
  data=pack(*row);want=pack(oracle(f,row))
  for k,exe in paths.items():assert call(exe,data,True)[0]==want,(f,k,row);checks+=1
 raw_count=0
 for pos in (4,3,5):
  data=pack(*final[pos]);want=pack(oracle(f,final[pos]));raw={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(p,index,k,pos)
    if j>=5:raw[k].append(ns)
  body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S299_SCORE",json.dumps({"package":p,"index":index,"family":f,"width":w,"mode":mode,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()},"paired":body["scalar"]["median_ns"]/body["candidate"]["median_ns"]}),flush=True)
  raw_count+=sum(len(v) for v in raw.values())
 print("STC_S299_ACCEPT",json.dumps({"package":p,"index":index,"family":f,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"runtime_init":False}),flush=True)
def run_lane(lane,c,t,pows,gf2_oracle):
 p=int(os.environ["PACKAGE"]);index=int(os.environ["INDEX"]);kind=os.environ["KIND"]
 assert 0<=p<2
 if kind=="gate":
  all_src=[candidate(p,i) for i in range(72)]
  assert all(len(set(all_src[i:i+12]))==12 for i in range(0,72,12))
  for i in range(6):
   for g in (0,11):regression(c,t,p,12*i+g,True)
 elif kind=="regression":regression(c,t,p,index)
 elif kind=="performance":performance(c,t,p,index)
 else:raise ValueError(kind)
