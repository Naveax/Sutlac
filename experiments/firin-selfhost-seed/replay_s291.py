"""S291 250 distinct period-reduced odd-power algorithms, with separate correctness and performance scopes."""
import json,os,random,re,subprocess
from test_stc_lea_muladd import source,pack,run,put,compile_stc,parser
from replay_s238 import sha,gitblob
from replay_s246_generic import parse,make,passbytes
from replay_s242 import FROZEN,NAMES,fixture,words_for,sizes,clock_ir,call,stats,RIVALS
from replay_s240 import cpu
from replay_s260 import build,static_ir,check_elf
from replay_s244 import oracle as affine_oracle
from replay_s245 import oracle as hash_oracle
from generate_s291 import PLAN,geometry,candidate as generate_candidate,mathematical_preflight
M=(1<<64)-1
CONFIG={"affine_sum":(10,6),"affine_bias":(30,6),"affine_multi":(5,64),"cfg_backedge":(19**8,64),"hash1":(1099511628211,64)}
def oracle(name,w):
 return hash_oracle(name,w) if name=="hash1" else affine_oracle(name,w)
def proof_emitter(c,t,clock=False,old=False):
 name=("emit_s288_static_direct" if old else "emit_s289_static_mul")+("_clock" if clock else "")+".stc"
 raw=source(name);img=compile_stc(c,raw);path=t/(("old" if old else "new")+("-clock" if clock else "-emitter"));put(path,img)
 st,ir=parser(c,raw);assert st==0 and run(path,ir)==(0,img)
 return path

def lower_candidate(c,opt,lane):
 src,table,widths,bits=generate_candidate(lane)
 entries=re.findall(rb"^set coef\[(\d+)\]=(\d+)\n",src,re.M)
 assert [(int(i),int(v)) for i,v in entries]==list(enumerate(table))
 stripped=re.sub(rb"^set coef\[\d+\]=\d+\n",b"",src,flags=re.M)
 raw=parse(c,src);bare=parse(c,stripped);ir=passbytes(opt,raw)
 assert ir==static_ir(bare,{0:table}) and ir!=raw and passbytes(opt,ir)==ir
 marked,inputs,_=clock_ir(bare)
 return src,raw,ir,static_ir(marked,{0:table}),table,widths,bits,inputs

def regression_one(c,t,lane,opt,em,clk):
 name,mode,g,widths,bits=geometry(lane)
 src,raw,ir,marked,table,_,_,inputs=lower_candidate(c,opt,lane)
 st,a=run(em,ir);assert st==0 and run(clk,ir)==(0,a);check_elf(a,table)
 st,b=run(clk,marked);assert st==0;check_elf(b,table)
 st,control=run(c/"emitter",raw);assert st==0
 ordinary=t/"reg-ordinary";timed=t/"reg-timed";runtime=t/"reg-runtime"
 put(ordinary,a);put(timed,b);put(runtime,control)
 rng=random.Random(291500+PLAN.index(lane))
 edges={0,1,M,1<<63,1<<bits,(1<<bits)-1,(1<<bits)+1}
 for shift in range(64):
  edges.update(((1<<shift)-1,1<<shift,(1<<shift)+1))
 cases=[words_for(name,n,rng) for n in sorted(edges)]
 cases += [words_for(name,rng.getrandbits(64),rng) for _ in range(64)]
 if name=="hash1":
  # Arbitrary keys and values must use the generic recurrence, never the odd-power shortcut.
  cases += [[n,rng.randrange(16),v] for n in (0,1,7,8,9,63,64,255,256) for v in (0,1<<63,rng.getrandbits(64),M)]
 checks=negative=0
 for w in cases:
  data=pack(*w);want=pack(oracle(name,w));assert len(w)==inputs
  assert call(ordinary,data,False)==want and call(timed,data,True)[0]==want and call(runtime,data,False)==want,(lane,w)
  checks+=3
 bad=[b"",b"\x01",pack(1)]
 if name=="hash1":bad += [pack(n,k,v) for n in (0,1,7,64,M) for k in (16,M,1<<63) for v in (0,1<<63)]
 for data in bad:
  want=run(runtime,data)
  assert want[0]!=0 and run(ordinary,data)==want,(lane,data,want)
  negative+=1
 print("STC_S291_REGRESSION",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"cases":len(cases),"period_bits":bits,"widths":widths,"source_blob":gitblob(src),"ir_sha256":sha(ir),"elf_sha256":sha(a),"clock_sha256":sha(b)}),flush=True)

def regression(c,t,lane):
 opt=make(c,t,"static-pass",source("rewrite_s264_interleaved_const.stc"))
 em=proof_emitter(c,t);clk=proof_emitter(c,t,True)
 if lane=="gate":
  print("STC_S291_PLAN_PREFLIGHT",json.dumps({"variants":len(PLAN),"mathematical_checks":mathematical_preflight()}),flush=True)
  for i in (0,49,50,99,100,149,150,199,200,249):
   regression_one(c,t,PLAN[i],opt,em,clk)
 else:regression_one(c,t,lane,opt,em,clk)

def run_lane(lane,c,t,pows,gf2_oracle):
 if lane=="gate":return regression(c,t,lane)
 if lane.startswith("reg-"):return regression(c,t,lane[4:])
 assert lane in PLAN
 name,mode,width,widths,bits=geometry(lane);idx=NAMES.index(name)
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 opt=make(c,t,"static-pass",source("rewrite_s264_interleaved_const.stc"))
 em=proof_emitter(c,t);clk=proof_emitter(c,t,True)
 original=fixture(name).encode();prior=source("s245_hash1.stc" if name=="hash1" else "s267_"+name+".stc")
 candidate,ir,new,new_clock,table,widths,bits,inputs=lower_candidate(c,opt,lane)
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
 a=t/"s291-ordinary";put(a,img);ordinary["s291"]=a
 a=t/"s291-timed";put(a,b);paths["s291"]=a
 meta["s291"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b),"table_sha256":sha(pack(*table)),"table_bytes":8*len(table)}
 # Same accepted S289 emitter; separately compile the historical fixed-width S283 source.
 old_src=source(f"s283_{name}_{mode}_w6.stc")
 old_widths=[6,8]
 while sum(old_widths)<64:old_widths.append(4)
 old_table=[pow(CONFIG[name][0],d<<sum(old_widths[:j]),1<<64) for j,w in enumerate(old_widths) for d in range(1<<w)]
 old_entries=re.findall(rb"^set coef\[(\d+)\]=(\d+)\n",old_src,re.M)
 assert [(int(i),int(v)) for i,v in old_entries]==list(enumerate(old_table))
 old_bare=parse(c,re.sub(rb"^set coef\[\d+\]=\d+\n",b"",old_src,flags=re.M))
 old_ir=passbytes(opt,parse(c,old_src));assert old_ir==static_ir(old_bare,{0:old_table})
 old_marked,old_inputs,_=clock_ir(old_bare);assert inputs==old_inputs
 st,old_img=run(em,old_ir);assert st==0 and run(clk,old_ir)==(0,old_img);check_elf(old_img,old_table)
 st,old_clock=run(clk,static_ir(old_marked,{0:old_table}));assert st==0;check_elf(old_clock,old_table)
 assert old_img!=img and old_clock!=b,"unchanged candidate"
 a=t/"s289-ordinary";put(a,old_img);ordinary["s289"]=a
 a=t/"s289-timed";put(a,old_clock);paths["s289"]=a
 meta["s289"]={"source_blob":gitblob(old_src),"ir_sha256":sha(old_ir),"elf_sha256":sha(old_img),"elf_bytes":len(old_img),"clock_sha256":sha(old_clock),"table_sha256":sha(pack(*old_table))}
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
  for k in ("historical","s289","s291"):assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 if name=="hash1":
  for n in (0,1,1<<32,1<<62,1<<63,M):
   for v in (0,1<<63):
    data=pack(n,7,v);want=pack(oracle(name,[n,7,v]))
    for k in ("historical","s289","s291"):
     assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want;checks+=2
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
  meta[k]={"argv":cmd,"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0],"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size}
 for w in final:
  data=pack(*w);want=pack(oracle(name,w))
  for k,exe in paths.items():assert call(exe,data,True)[0]==want,(k,w);checks+=1
 print("STC_S291_FAMILY",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"variants":meta,"static_pass_sha256":sha(opt.read_bytes()),"static_emitter_sha256":sha(em.read_bytes()),"static_clock_emitter_sha256":sha(clk.read_bytes()),"table_entries":len(table),"widths":widths,"period_bits":bits,"paired_elf_reduction":meta["s289"]["elf_bytes"]-meta["s291"]["elf_bytes"],"runtime_initializer_elf_bytes":control.stat().st_size}),flush=True)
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
  print("STC_S291_SCORE",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S291_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"warmups":5,"retained_per_series":101,"runtime_init":False,"default_pipeline":"OPEN"}),flush=True)
