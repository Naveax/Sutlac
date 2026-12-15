"""S287 general proven static-array index bounds elimination; exact S283 source and paired old emitter."""
import json,os,random,re,subprocess
from test_stc_lea_muladd import source,pack,run,put,compile_stc,parser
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
def proof_emitter(c,t,clock=False):
 name="emit_s287_static_proof_clock.stc" if clock else "emit_s287_static_proof.stc"
 raw=source(name);img=compile_stc(c,raw);path=t/("proof-clock" if clock else "proof-emitter");put(path,img)
 st,ir=parser(c,raw);assert st==0 and run(path,ir)==(0,img)
 return path

def probe(c,t,old,new,rng):
 checks=negative=removed=0
 for size in (1,3,8,17,32,65,129):
  vals=[rng.getrandbits(64) for _ in range(size)]
  patterns=[("0",lambda x:0,True),("x",lambda x:x,False),
   ("x%8",lambda x:x%8,size>=8),("2+x%8",lambda x:2+x%8,size>=10),
   ("2+shr64(x,3)%8",lambda x:2+(x>>3)%8,size>=10),
   ("18446744073709551615+x%8",lambda x:(M+x%8)&M,False),
   ("x%0",None,False)]
  for expr,model,proven in patterns:
   src=f"array coef[{size}]\nlet x=input64\nwrite64 97\nwrite64 coef[{expr}]\nexit 0\n"
   ir=static_ir(parse(c,src),{0:vals})
   st,a=run(old,ir);assert st==0
   st,b=run(new,ir);assert st==0
   assert len(a)-len(b)==(16 if proven else 0),(size,expr,len(a),len(b))
   if not proven:assert a==b
   check_elf(b,vals);removed+=len(a)-len(b)
   pa=t/"probe-old";pb=t/"probe-new";put(pa,a);put(pb,b)
   for x in (0,1,7,8,15,16,63,64,M,1<<63,rng.getrandbits(64)):
    k=model(x) if model else 0
    want=(75,pack(97)) if model is None else (0,pack(97,vals[k])) if k<size else (76,pack(97))
    assert run(pa,pack(x))==want and run(pb,pack(x))==want,(size,expr,x)
    if want[0]:negative+=2
    else:checks+=2
 return checks,negative,removed

def run_lane(lane,c,t,pows,gf2_oracle):
 kind,ws=lane.rsplit("-w",1);name,mode=kind.rsplit("-",1);width=int(ws);assert name in ("affine_multi","cfg_backedge","hash1") and mode in ("nested","hybrid") and 6<=width<=10
 assert name!="cfg_backedge" or mode=="nested"
 idx=NAMES.index(name);base,bits=CONFIG[name];radix=1<<width;rows=(bits+width-1)//width
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 opt=make(c,t,"static-pass",source("rewrite_s264_interleaved_const.stc"))
 oldem=build(c,t);oldclk=build(c,t,True);em=proof_emitter(c,t);clk=proof_emitter(c,t,True)
 original=fixture(name).encode();prior=source("s245_hash1.stc" if name=="hash1" else "s267_"+name+".stc")
 candidate=source(f"s283_{name}_{mode}_w{width}.stc")
 window_control=source(f"s278_{name}_w6.stc")
 widths=[width,min(8,16-width)]
 while sum(widths)<64:widths.append(4)
 offsets=[sum(widths[:j]) for j in range(len(widths))]
 table=[pow(base,d<<shift,1<<64) for w,shift in zip(widths,offsets) for d in range(1<<w)]
 control_table=[pow(base,d<<(6*j),1<<64) for j in range((64+5)//6) for d in range(64)]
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
 a=t/"s287-ordinary";put(a,img);ordinary["s287"]=a
 a=t/"s287-timed";put(a,b);paths["s287"]=a
 meta["s287"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b),"table_sha256":sha(pack(*table)),"table_bytes":8*len(table)}
 # Identical source and IR, previous emitter: isolated optimization control.
 st,old_img=run(oldem,new);assert st==0 and run(oldclk,new)==(0,old_img);check_elf(old_img,table)
 st,old_clock=run(oldclk,new_clock);assert st==0;check_elf(old_clock,table)
 assert len(old_img)>len(img) and len(old_clock)>len(b)
 a=t/"s283-ordinary";put(a,old_img);ordinary["s283"]=a
 a=t/"s283-timed";put(a,old_clock);paths["s283"]=a
 meta["s283"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(old_img),"elf_bytes":len(old_img),"clock_sha256":sha(old_clock),"table_sha256":sha(pack(*table))}
 # Separately compile fixed radix-64 controls; their table geometry differs.
 for label,control_src in (("s278",window_control),("s281",source(f"s281_{name}_{mode}_w6.stc"))):
  old_entries=re.findall(rb"^set coef\[(\d+)\]=(\d+)\n",control_src,re.M)
  assert [(int(i),int(v)) for i,v in old_entries]==list(enumerate(control_table))
  old_bare=parse(c,re.sub(rb"^set coef\[\d+\]=\d+\n",b"",control_src,flags=re.M))
  old_raw=parse(c,control_src);old=passbytes(opt,old_raw)
  assert old==static_ir(old_bare,{0:control_table})
  old_marked,old_inputs,_=clock_ir(old_bare);assert old_inputs==inputs
  st,old_img=run(oldem,old);assert st==0 and run(oldclk,old)==(0,old_img);check_elf(old_img,control_table)
  st,old_clock=run(oldclk,static_ir(old_marked,{0:control_table}));assert st==0;check_elf(old_clock,control_table)
  a=t/(label+"-ordinary");put(a,old_img);ordinary[label]=a
  a=t/(label+"-timed");put(a,old_clock);paths[label]=a
  meta[label]={"source_blob":gitblob(control_src),"ir_sha256":sha(old),"elf_sha256":sha(old_img),"elf_bytes":len(old_img),"clock_sha256":sha(old_clock),"table_sha256":sha(pack(*control_table)),"table_bytes":8*len(control_table)}
 # Ordinary STC source with actual initializer stores is an independent semantic control.
 st,img=run(c/"emitter",ir);assert st==0;control=t/"runtime-init";put(control,img)
 rng=random.Random(35035+idx);tr,ho,fin=sizes(name)
 first=[words_for(name,n,rng) for n in (*tr,*ho)];final=[words_for(name,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 checks,negative,probe_bytes=probe(c,t,oldem,em,random.Random(287000+idx*100+width*2+(mode=="hybrid")))
 print("STC_S287_PROBE",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"removed_bytes":probe_bytes}),flush=True)
 for w in first+final+[words_for(name,n,rng) for n in (0,1,2,7,31,63,64,65,127,256,*[rng.randrange(1025) for _ in range(24)])]:
  data=pack(*w);want=pack(oracle(name,w));assert len(w)==inputs
  for k in ordinary:assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 # Full-u64 exponent boundaries, including wraparound of cfg_backedge's 8*n-1.
 for n in (0,1,63,64,65,1<<32,1<<61,1<<63,M-1,M,*[rng.getrandbits(64) for _ in range(48)]):
  w=words_for(name,n,rng);data=pack(*w);want=pack(oracle(name,w))
  for k in ("historical","s278","s281","s283","s287"):assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 if name=="hash1":
  for n in (0,1,1<<32,1<<62,1<<63,M):
   for v in (0,1<<63):
    data=pack(n,7,v);want=pack(oracle(name,[n,7,v]))
    for k in ("historical","s278","s281","s283","s287"):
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
 print("STC_S287_FAMILY",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"variants":meta,"static_pass_sha256":sha(opt.read_bytes()),"static_emitter_sha256":sha(em.read_bytes()),"static_clock_emitter_sha256":sha(clk.read_bytes()),"table_entries":len(table),"widths":widths,"control_width":6,"proof_probe_bytes":probe_bytes,"paired_elf_reduction":meta["s283"]["elf_bytes"]-meta["s287"]["elf_bytes"],"runtime_initializer_elf_bytes":control.stat().st_size}),flush=True)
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
  print("STC_S287_SCORE",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S287_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"warmups":5,"retained_per_series":101,"runtime_init":False,"default_pipeline":"OPEN"}),flush=True)
