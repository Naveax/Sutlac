"""S267 exact native streaming admission; historical candidates are controls.
No automatic default-pipeline or production claim."""
import json,os,random,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
from replay_s246_generic import parse,make,passbytes,words
import replay_s244 as a244
import replay_s245 as a245
import replay_s246 as a246
M=(1<<64)-1
FAMILIES=["cell_add","cell_sub","cell_xor","cell_mul","simd_add_127","simd_add_512","simd_add_2048","simd_add_4096","dual_same","dual_different","dual_adjacent","reuse2","reuse8","affine_sum","affine_bias","affine_multi","cfg_backedge","coupled_compact","odd0","hash5","invariant","repeated","affine_cancel","cfg_loop","fib_compact"]
REUSED=["affine_cancel","cfg_loop","fib_compact"]
def historical(name):
 if name.startswith(("affine_","cfg_")) or name.endswith("_compact"):return "s244"
 if name.startswith(("dual_","reuse")):return "s246"
 return "s245"
def oracle(name,w):
 h=historical(name)
 return (a244 if h=="s244" else a246 if h=="s246" else a245).oracle(name,w)
def build_rule(c,t,raw,new):
 a,b=words(raw),words(new)
 assert raw!=new and 0<len(a)<=1024 and 0<len(b)<=1024,(len(a),len(b))
 src=source("rewrite_s267_stream_template.stc")
 for key,v in (("pn",len(a)),("rn",len(b))):
  old=f"let {key}=0\n".encode();assert src.count(old)==1
  src=src.replace(old,f"let {key}={v}\n".encode())
 for key,seq in (("pat",a),("repl",b)):
  old=f"set {key}[0]=0\n".encode();assert src.count(old)==1
  src=src.replace(old,"".join(f"set {key}[{i}]={v}\n" for i,v in enumerate(seq)).encode())
 p=make(c,t,"stream-rule",src)
 assert passbytes(p,raw)==new and passbytes(p,new)==new
 negative=0
 for i in range(len(a)):
  mut=a[:];mut[i]^=1;v=pack(*mut)
  assert passbytes(p,v)==v;negative+=1
 for v in (b"",raw[:-1],raw+b"x",b"x"*8192,b"x"*8193,pack(*a,0)):
  assert passbytes(p,v)==v;negative+=1
 return p,negative
def run_lane(lane,c,t,pows,gf2_oracle):
 assert lane in FAMILIES
 idx=NAMES.index(lane);timer=t/"s171-clock-fixed"/"emitter"
 assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 original=fixture(lane).encode();prior=source(historical(lane)+"_"+lane+".stc")
 candidate=prior if lane in REUSED else source("s267_"+lane+".stc")
 raw,new=parse(c,original),parse(c,candidate)
 rule,negative=build_rule(c,t,raw,new)
 lowered=passbytes(rule,raw);assert lowered==new
 sources={"original":original,"guarded":candidate}
 if prior!=candidate:sources["historical"]=prior
 ordinary={};paths={};meta={};inputs=None
 for k,src in sources.items():
  ir=lowered if k=="guarded" else parse(c,src)
  st,img=run(c/"emitter",ir);assert st==0 and run(timer,ir)==(0,img)
  marked,ninputs,_=clock_ir(ir)
  if inputs is None:inputs=ninputs
  assert inputs==ninputs
  st,timed=run(timer,marked);assert st==0
  ordinary[k]=t/(k+"-ordinary");put(ordinary[k],img)
  paths[k]=t/(k+"-timed");put(paths[k],timed)
  meta[k]={"source_sha256":sha(src),"source_blob":gitblob(src),"elf_sha256":sha(img),"elf_bytes":len(img),"clock_sha256":sha(timed),"clock_bytes":len(timed)}
 rng=random.Random(35035+idx);tr,ho,fin=sizes(lane)
 first=[words_for(lane,n,rng) for n in (*tr,*ho)];final=[words_for(lane,n,rng) for n in fin]
 assert len(final)==6 and len({pack(*x) for x in first+final})==12
 bound=int(lane.rsplit("_",1)[1]) if lane.startswith("simd_add") else 2048 if lane.startswith("dual_") else 512
 corpus=first+final+[words_for(lane,min(n,bound),rng) for n in (0,1,2,3,4,7,8,15,16,63,64,65,127,128,*[rng.randrange(bound+1) for _ in range(32)])]
 for n in (0,1,3,4,5,63,64,65):
  for v in (0,1,M,1<<63):
   w=words_for(lane,min(n,bound),rng)
   for j in range(1,len(w)):w[j]=v
   if lane.startswith(("cell_","hash")):w[1]=v%16
   if lane.startswith("reuse"):w[1]=v%4096
   corpus.append(w)
 checks=runtime_negative=wide_checks=0
 for w in corpus:
  assert len(w)==inputs;data=pack(*w);want=pack(oracle(lane,w))
  for k,p in ordinary.items():assert call(p,data,False)==want,(lane,k,w);checks+=1
  for k,p in paths.items():assert call(p,data,True)[0]==want,(lane,k,w);checks+=1
 if lane.startswith(("affine_","cfg_","cell_","hash")) or lane.endswith("_compact") or lane=="odd0":
  for n in (1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(16)]):
   w=words_for(lane,n,rng);want=pack(oracle(lane,w));data=pack(*w)
   for k in ordinary:
    if k!="original":
     assert call(ordinary[k],data,False)==want and call(paths[k],data,True)[0]==want,(lane,k,w);wide_checks+=2
 bad=[]
 if lane.startswith(("cell_","hash","reuse")):
  limit=4096 if lane.startswith("reuse") else 16
  bad=[(n,k,7) for n in (0,1,4) for k in (limit,M,1<<63)]
 elif lane.startswith(("simd_add","dual_")):
  bad=[(bound+1,3,7)]
 for w in bad:
  for k,p in ordinary.items():
   q=subprocess.run([p],input=pack(*w),capture_output=True,timeout=30)
   assert (q.returncode,q.stdout,q.stderr)==(76,b"",b""),(lane,k,q.returncode)
   runtime_negative+=1
 for k in RIVALS:
  exe=t/k
  if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
  else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
  subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
  meta[k]={"argv":cmd,"elf_sha256":sha(exe.read_bytes()),"elf_bytes":exe.stat().st_size,"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
 print("STC_S267_FAMILY",json.dumps({"family":lane,"cpu":cpu(),"source_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip(),"fixture_blob":gitblob((FROZEN/"fixtures.py").read_bytes()),"reference_c_blob":gitblob((FROZEN/"reference.c").read_bytes()),"reference_rs_blob":gitblob((FROZEN/"reference.rs").read_bytes()),"rule_sha256":sha(rule.read_bytes()),"original_ir":sha(raw),"replacement_ir":sha(new),"reused_candidate":lane in REUSED,"variants":meta,"scope":"cold body clock; no default-pipeline claim"}),flush=True)
 for w in final:
  data=pack(*w);want=pack(oracle(lane,w))
  for k,p in paths.items():assert call(p,data,True)[0]==want,(lane,k,w);checks+=1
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
  print("STC_S267_SCORE",json.dumps({"family":lane,"n":str(w[0]),"position":pos,"cpu":cpu(),"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"ratios":ratios,"fivefold":{k:v>=5 for k,v in ratios.items()}}),flush=True)
  raw_count+=sum(len(v) for v in samples.values())
 print("STC_S267_ACCEPT",json.dumps({"lane":lane,"cpu":cpu(),"oracle":checks,"wide_oracle":wide_checks,"negative":runtime_negative,"rule_fallback":negative,"profiles":3,"raw":raw_count,"pure_STC":True,"default_pipeline":"OPEN","production":False}),flush=True)
