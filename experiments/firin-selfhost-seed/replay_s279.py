"""S279 fixed-base modular powers, native immutable table lowering.
All source constants are mathematical powers, not frozen input/output answers.
Native S264 constant initializer pass must reproduce the independently
constructed static descriptor exactly. Generated ELF has no table stores.
S279 uses fixed-index unrolled windows, preserves all 64-bit exponent bits, and unrolls general hash recurrence. Same-radix S278 paired control."""
import json,os,random,re,subprocess
from test_stc_lea_muladd import source,pack,run,put
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes
from replay_s242 import FROZEN,NAMES,fixture,words_for,sizes,clock_ir,call,stats,RIVALS
from replay_s240 import cpu
from replay_s260 import build,static_ir,check_elf
from replay_s244 import oracle as affine_oracle
from replay_s245 import oracle as hash_oracle
M=(1<<64)-1
CONFIG={"affine_sum":(10,6),"affine_bias":(30,6),"affine_multi":(5,64),"cfg_backedge":(19**8,64),"hash1":(1099511628211,64)}
def oracle(name,w):
 return hash_oracle(name,w) if name=="hash1" else affine_oracle(name,w)
def run_lane(lane,c,t,pows,gf2_oracle):
 name,ws=lane.rsplit("-w",1);width=int(ws);assert name in CONFIG and 2<=width<=6
 idx=NAMES.index(name);base,bits=CONFIG[name];radix=1<<width;rows=(bits+width-1)//width
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 opt=make(c,t,"static-pass",source("rewrite_s264_interleaved_const.stc"))
 em=build(c,t);clk=build(c,t,True)
 original=fixture(name).encode();prior=source("s245_hash1.stc" if name=="hash1" else "s267_"+name+".stc")
 candidate=source(f"s279_{name}_w{width}.stc")
 window_control=source(f"s278_{name}_w{width}.stc")
 table=[pow(base,d<<(width*j),1<<64) for j in range(rows) for d in range(radix)]
 entries=re.findall(rb"^set coef\[(\d+)\]=(\d+)\n",candidate,re.M)
 assert [(int(i),int(v)) for i,v in entries]==list(enumerate(table))
 stripped=re.sub(rb"^set coef\[\d+\]=\d+\n",b"",candidate,flags=re.M)
 ir=parse(c,candidate);bare=parse(c,stripped);new=passbytes(opt,ir)
 assert new==static_ir(bare,{0:table}) and new!=ir and passbytes(opt,new)==new
 timed_ir,inputs,_=clock_ir(bare);new_clock=static_ir(timed_ir,{0:table})
 ordinary={};paths={};meta={}
 for k,src in (("original",original),("historical",prior)):
  raw=parse(c,src);st,img=run(c/"emitter",raw);assert st==0 and run(timer,raw)==(0,img)
  a=t/(k+"-ordinary");put(a,img);ordinary[k]=a
  marked,ninputs,_=clock_ir(raw);assert ninputs==inputs
  st,b=run(timer,marked);assert st==0
  a=t/(k+"-timed");put(a,b);paths[k]=a
  meta[k]={"source_blob":gitblob(src),"ir_sha256":sha(raw),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b)}
 st,img=run(em,new);assert st==0 and run(clk,new)==(0,img);check_elf(img,table)
 st,b=run(clk,new_clock);assert st==0;check_elf(b,table)
 a=t/"s279-ordinary";put(a,img);ordinary["s279"]=a
 a=t/"s279-timed";put(a,b);paths["s279"]=a
 meta["s279"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b),"table_sha256":sha(pack(*table)),"table_bytes":8*len(table)}
 # Same-radix S278 is a separately compiled and timed paired control.
 old_entries=re.findall(rb"^set coef\[(\d+)\]=(\d+)\n",window_control,re.M)
 assert [(int(i),int(v)) for i,v in old_entries]==list(enumerate(table))
 old_bare=parse(c,re.sub(rb"^set coef\[\d+\]=\d+\n",b"",window_control,flags=re.M))
 old_raw=parse(c,window_control);old=passbytes(opt,old_raw)
 assert old==static_ir(old_bare,{0:table})
 old_marked,old_inputs,_=clock_ir(old_bare);assert old_inputs==inputs
 st,old_img=run(em,old);assert st==0 and run(clk,old)==(0,old_img);check_elf(old_img,table)
 st,old_clock=run(clk,static_ir(old_marked,{0:table}));assert st==0;check_elf(old_clock,table)
 a=t/"s278-ordinary";put(a,old_img);ordinary["s278"]=a
 a=t/"s278-timed";put(a,old_clock);paths["s278"]=a
 meta["s278"]={"source_blob":gitblob(window_control),"ir_sha256":sha(old),"elf_sha256":sha(old_img),"elf_bytes":len(old_img),"clock_sha256":sha(old_clock),"table_sha256":sha(pack(*table))}
 # Ordinary STC source with actual initializer stores is an independent semantic control.
 st,img=run(c/"emitter",ir);assert st==0;control=t/"runtime-init";put(control,img)
 rng=random.Random(35035+idx);tr,ho,fin=sizes(name)
 first=[words_for(name,n,rng) for n in (*tr,*ho)];final=[words_for(name,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 checks=negative=0
 for w in first+final+[words_for(name,n,rng) for n in (0,1,2,7,31,63,64,65,127,256,*[rng.randrange(1025) for _ in range(24)])]:
  data=pack(*w);want=pack(oracle(name,w));assert len(w)==inputs
  for k in ordinary:assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 # Full-u64 exponent boundaries, including wraparound of cfg_backedge's 8*n-1.
 for n in (0,1,63,64,65,1<<32,1<<61,1<<63,M-1,M,*[rng.getrandbits(64) for _ in range(48)]):
  w=words_for(name,n,rng);data=pack(*w);want=pack(oracle(name,w))
  for k in ("historical","s278","s279"):assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 if name=="hash1":
  for n in (0,1,7,63,127):
   for v in (0,1<<63,rng.getrandbits(64)):
    w=[n,7,v];want=pack(oracle(name,w));data=pack(*w)
    for exe in ordinary.values():assert call(exe,data,False)==want;checks+=1
   for key in (16,M,1<<63):
    data=pack(n,key,0)
    for exe in (*ordinary.values(),control):assert run(exe,data)==(76,b"");negative+=1
 for data in (b"",pack(1),b"\x01"):
  for exe in (*ordinary.values(),control):assert run(exe,data)==run(ordinary["original"],data);negative+=1
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size}
 for w in final:
  data=pack(*w);want=pack(oracle(name,w))
  for k,exe in paths.items():assert call(exe,data,True)[0]==want,(k,w);checks+=1
 print("STC_S279_FAMILY",json.dumps({"family":name,"width":width,"cpu":cpu(),"variants":meta,"static_pass_sha256":sha(opt.read_bytes()),"static_emitter_sha256":sha(em.read_bytes()),"static_clock_emitter_sha256":sha(clk.read_bytes()),"table_entries":len(table),"runtime_initializer_elf_bytes":control.stat().st_size}),flush=True)
 raw_count=0
 for pos in (4,3,5):
  w=final[pos];data=pack(*w);want=pack(oracle(name,w));samples={k:[] for k in paths}
  for j in range(106):
   order=list(paths);rng.shuffle(order)
   for k in order:
    got,ns=call(paths[k],data,True);assert got==want,(name,width,k,pos)
    if j>=5:samples[k].append(ns)
  body={k:stats(v) for k,v in samples.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"])
  ratios={k:body[fast]["median_ns"]/body[k]["median_ns"] for k in ordinary}
  print("STC_S279_SCORE",json.dumps({"family":name,"width":width,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S279_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"runtime_init":False,"default_pipeline":"OPEN"}),flush=True)
