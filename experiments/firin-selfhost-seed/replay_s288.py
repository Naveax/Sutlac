"""S288 fixed-address x86-64 ELF direct static loads, same S283 source and S287 control."""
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
def proof_emitter(c,t,clock=False,old=False):
 name=("emit_s287_static_proof" if old else "emit_s288_static_direct")+("_clock" if clock else "")+".stc"
 raw=source(name);img=compile_stc(c,raw);path=t/(("old" if old else "new")+("-clock" if clock else "-emitter"));put(path,img)
 st,ir=parser(c,raw);assert st==0 and run(path,ir)==(0,img)
 return path

def generated(c,t,lane):
 shard=int(lane.split("-")[1]);assert 0<=shard<75
 rng=random.Random(288000+shard)
 old=proof_emitter(c,t,old=True);new=proof_emitter(c,t)
 oldclk=proof_emitter(c,t,True,True);newclk=proof_emitter(c,t,True)
 checks=negative=removed=timed_checks=0
 fingerprints=[]
 # Every shard uses a different table geometry and independently seeded values.
 # Six groups cover literal, masked, offset, shifted, unknown/trapping, CFG and multi-table accesses.
 for j in range(18):
  mode=j%6
  bits=1+(shard+j)%8;rad=1<<bits;shift=(shard*7+j*3)%64
  offset=(shard*13+j*7)%97
  size=rad+offset+1+(shard*17+j*19)%103
  vals=[rng.getrandbits(64) for _ in range(size)]
  other=[rng.getrandbits(64) for _ in range(1+(shard+j)%31)]
  if mode==0:
   k=(shard+j*11)%size;expr=str(k);model=lambda x,k=k:k;proven=1
  elif mode==1:
   expr=f"x%{rad}";model=lambda x,rad=rad:x%rad;proven=1
  elif mode==2:
   expr=f"{offset}+x%{rad}";model=lambda x,rad=rad,offset=offset:offset+x%rad;proven=1
  elif mode==3:
   expr=f"{offset}+shr64(x,{shift})%{rad}";model=lambda x,rad=rad,offset=offset,shift=shift:offset+(x>>shift)%rad;proven=1
  elif mode==4:
   if j==4:expr="x";model=lambda x:x
   elif j==10:expr="x%0";model=None
   else:expr=f"{M}+x%{rad}";model=lambda x,rad=rad:(M+x%rad)&M
   proven=0
  else:
   expr=f"x%{rad}";model=lambda x,rad=rad:x%rad;proven=2
  if mode==5:
   src=f"array a[{size}]\narray b[{len(other)}]\nlet x=input64\nlet y=0\nif x%2==0\nset y=a[{expr}]\nelse\nset y=a[{expr}]^b[0]\nend\nwrite64 y\nexit 0\n"
   proven=3
   tables={0:vals,1:other};tail=vals+other
  else:
   src=f"array a[{size}]\nlet x=input64\nwrite64 97\nwrite64 a[{expr}]\nexit 0\n"
   tables={0:vals};tail=vals
  plain=parse(c,src);ir=static_ir(plain,tables);fingerprints.append(sha(ir))
  st,a=run(old,ir);assert st==0
  st,b=run(new,ir);assert st==0 and run(newclk,ir)==(0,b)
  assert len(a)-len(b)==8*proven,(shard,j,expr,len(a),len(b))
  if not proven:assert a==b
  check_elf(a,tail);check_elf(b,tail);removed+=len(a)-len(b)
  pa=t/"gen-old";pb=t/"gen-new";put(pa,a);put(pb,b)
  # Clock instrumentation is only applied to the single-write CFG programs.
  if mode==5:
   marked,_,_=clock_ir(plain);marked=static_ir(marked,tables)
   st,ta=run(oldclk,marked);assert st==0
   st,tb=run(newclk,marked);assert st==0 and len(ta)-len(tb)==8*proven
   pta=t/"gen-old-timed";ptb=t/"gen-new-timed";put(pta,ta);put(ptb,tb)
  for x in (0,1,rad-1,rad,size-1,size,M,1<<63,*[rng.getrandbits(64) for _ in range(8)]):
   k=model(x) if model else 0
   if mode==5:
    y=vals[k]^(other[0] if x%2 else 0);want=(0,pack(y))
    assert call(pta,pack(x),True)[0]==want[1] and call(ptb,pack(x),True)[0]==want[1];timed_checks+=2
   else:want=(75,pack(97)) if model is None else (0,pack(97,vals[k])) if k<size else (76,pack(97))
   assert run(pa,pack(x))==want and run(pb,pack(x))==want,(shard,j,x)
   if want[0]:negative+=2
   else:checks+=2
 assert len(set(fingerprints))==18
 print("STC_S288_GENERATED_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"programs":18,"oracle":checks+timed_checks,"negative":negative,"timed_oracle":timed_checks,"removed_bytes":removed,"ir_sha256":fingerprints}),flush=True)

def run_lane(lane,c,t,pows,gf2_oracle):
 if lane.startswith("probe-"):return generated(c,t,lane)
 kind,ws=lane.rsplit("-w",1);name,mode=kind.rsplit("-",1);width=int(ws);assert name in ("affine_multi","cfg_backedge","hash1") and mode in ("nested","hybrid") and 6<=width<=10
 assert name!="cfg_backedge" or mode=="nested"
 idx=NAMES.index(name);base,bits=CONFIG[name];radix=1<<width;rows=(bits+width-1)//width
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 opt=make(c,t,"static-pass",source("rewrite_s264_interleaved_const.stc"))
 oldem=proof_emitter(c,t,old=True);oldclk=proof_emitter(c,t,True,True);em=proof_emitter(c,t);clk=proof_emitter(c,t,True)
 original=fixture(name).encode();prior=source("s245_hash1.stc" if name=="hash1" else "s267_"+name+".stc")
 candidate=source(f"s283_{name}_{mode}_w{width}.stc")
 widths=[width,min(8,16-width)]
 while sum(widths)<64:widths.append(4)
 offsets=[sum(widths[:j]) for j in range(len(widths))]
 table=[pow(base,d<<shift,1<<64) for w,shift in zip(widths,offsets) for d in range(1<<w)]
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
 a=t/"s288-ordinary";put(a,img);ordinary["s288"]=a
 a=t/"s288-timed";put(a,b);paths["s288"]=a
 meta["s288"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(b),"table_sha256":sha(pack(*table)),"table_bytes":8*len(table)}
 # Identical source and IR, previous emitter: isolated optimization control.
 st,old_img=run(oldem,new);assert st==0 and run(oldclk,new)==(0,old_img);check_elf(old_img,table)
 st,old_clock=run(oldclk,new_clock);assert st==0;check_elf(old_clock,table)
 assert len(old_img)>len(img) and len(old_clock)>len(b)
 a=t/"s287-ordinary";put(a,old_img);ordinary["s287"]=a
 a=t/"s287-timed";put(a,old_clock);paths["s287"]=a
 meta["s287"]={"source_blob":gitblob(candidate),"ir_sha256":sha(new),"elf_sha256":sha(old_img),"elf_bytes":len(old_img),"clock_sha256":sha(old_clock),"table_sha256":sha(pack(*table))}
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
  for k in ("historical","s287","s288"):assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(name,width,k,w);checks+=2
  assert call(control,data,False)==want;checks+=1
 if name=="hash1":
  for n in (0,1,1<<32,1<<62,1<<63,M):
   for v in (0,1<<63):
    data=pack(n,7,v);want=pack(oracle(name,[n,7,v]))
    for k in ("historical","s287","s288"):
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
 print("STC_S288_FAMILY",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"variants":meta,"static_pass_sha256":sha(opt.read_bytes()),"static_emitter_sha256":sha(em.read_bytes()),"static_clock_emitter_sha256":sha(clk.read_bytes()),"table_entries":len(table),"widths":widths,"paired_elf_reduction":meta["s287"]["elf_bytes"]-meta["s288"]["elf_bytes"],"runtime_initializer_elf_bytes":control.stat().st_size}),flush=True)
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
  print("STC_S288_SCORE",json.dumps({"family":name,"mode":mode,"width":width,"cpu":cpu(),"position":pos,"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S288_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"negative":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"warmups":5,"retained_per_series":101,"runtime_init":False,"default_pipeline":"OPEN"}),flush=True)
