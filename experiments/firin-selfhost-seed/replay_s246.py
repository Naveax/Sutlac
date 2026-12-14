"""S244 exact-family source-level optimized candidates, independent original corpus.
Not generic compiler rewriting; frozen source and rivals unchanged."""
import json,os,random,struct,subprocess
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
M=(1<<64)-1
GROUPS={"reuse":["reuse2","reuse4","reuse8"],"dual":["dual_same","dual_different","dual_adjacent"],"seq":["ssa_seq_1","ssa_seq_8","ssa_seq_32","ssa_seq_128"],"ipa":["ipa_projection"],"mod":["mod_runtime_one","mod_runtime_mask","mod_runtime_small","mod_runtime_wide"],"simd-xor":["simd_xor_127","simd_xor_512","simd_xor_2048","simd_xor_4096"]}
def mul(a,b):
 return [[sum(a[i][k]*b[k][j] for k in range(len(b)))&M for j in range(len(b[0]))] for i in range(len(a))]
def power(a,n):
 z=[[int(i==j) for j in range(len(a))] for i in range(len(a))]
 while n:
  if n&1:z=mul(z,a)
  a=mul(a,a);n>>=1
 return z
from replay_s242 import split
from replay_s246_generic import straight,even
from replay_s233 import expected
MARK=0x2462462462462462
def lower_xor(ir):
 prefix,base,ops=split(ir);assert base==0 and prefix[0]==1
 matches=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,MARK),(8,3)]]
 assert len(matches)==1
 lo=matches[0];hi=lo+1;repl=[(6,0),(6,2),(6,1),(50,0)]
 delta=len(repl)-1;out=[]
 for i,(op,arg) in enumerate(ops):
  if i==lo:out.extend(repl)
  if lo<=i<hi:continue
  if op in (15,16):
   assert arg<=lo or hi<=arg
   if hi<=arg:arg+=delta
  out.append((op,arg))
 return pack(*prefix,0,len(out),*(v for pair in out for v in pair))
def oracle(name,w):
 n=w[0]
 if name.startswith("reuse"):
  k,v=w[1:];assert k<4096;t=7
  for _ in range(n):
   for j in range(int(name[5:])):
    op=j%4
    t=((t+v) if op==0 else (t^v) if op==1 else (t*v) if op==2 else (t-v))&M
  return t
 if name.startswith("dual_"):
  x,y=w[1:];assert n<=2048;t=7;u=11
  for i in range(n):
   a=((i*i)^x)+y;b=((i*i)^y)+x if name=="dual_different" else a
   t=(t+a)&M;u^=b&M
  return t^u
 if name.startswith("ssa_seq"):
  a,b,c,d,e,f,g=w[1:];t=n
  for _ in range(int(name.rsplit("_",1)[1])):
   t=((((((t+a)&M)^b)*c-d+e)&M)^f)+g;t&=M
  return t
 if name=="ipa_projection":return ((n+1)<<63)&M
 if name.startswith("mod_runtime"):
  a,m=w[1:];t=7
  if m==1:return 0 if n else t
  for i in range(n):t=(((t^a)+i)&M)%m
  return t
 if name.startswith("simd_xor"):
  x,y=w[1:];assert n<=int(name.rsplit("_",1)[1])
  t=7
  for i in range(n):t^=(i*x+y)&M
  return t
 raise AssertionError(name)
def run_lane(lane,compiler,t,pows,gf2_oracle):
 if lane=="straight":straight(compiler,t);return
 if lane=="even-rule":even(compiler,t);return
 assert lane in GROUPS
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 checks=profiles=raw_count=0
 for name in GROUPS[lane]:
  idx=NAMES.index(name);work=t/name;work.mkdir()
  original=fixture(name).encode();candidate=source("s246_"+name+".stc")
  st,ir=parser(compiler,candidate);assert st==0
  if name.startswith("simd_xor"):ir=lower_xor(ir)
  st,plain=run(compiler/"emitter",ir);assert st==0 and run(timer,ir)==(0,plain)
  marked,inputs,_=clock_ir(ir);st,body=run(timer,marked);assert st==0
  ordinary=work/"ordinary";put(ordinary,plain)
  paths={"stc":work/"stc"};put(paths["stc"],body)
  st,orig_ir=parser(compiler,original);assert st==0
  st,orig_img=run(compiler/"emitter",orig_ir);assert st==0
  orig=work/"original";put(orig,orig_img)
  rng=random.Random(35035+idx);tr,ho,fin=sizes(name)
  prior=[words_for(name,n,rng) for n in (*tr,*ho)];final=[words_for(name,n,rng) for n in fin]
  assert len(final)==6 and len({pack(*x) for x in prior+final})==12
  # Compare actual original STC for bounded cases, plus independent matrix oracles at full u64.
  for n in (0,1,2,3,7,16,63,64):
   w=words_for(name,n,rng);want=pack(oracle(name,w));assert call(orig,pack(*w),False)==want;assert call(ordinary,pack(*w),False)==want;checks+=2
  wide=name.startswith("ssa_seq") or name in ("ipa_projection","mod_runtime_one")
  bound=int(name.rsplit("_",1)[1]) if name.startswith("simd_xor") else 2048 if name.startswith("dual_") else 1024
  extra=(0,1,63,64,65,127,1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(64)]) if wide else (0,1,63,64,65,127,*[rng.randrange(bound+1) for _ in range(67)])
  for n in extra:
   if not wide:n=min(n,bound)
   w=words_for(name,n,rng);want=pack(oracle(name,w));assert call(ordinary,pack(*w),False)==want;assert call(paths["stc"],pack(*w),True)[0]==want;checks+=2
  negatives=[]
  if name.startswith("simd_xor") or name.startswith("dual_"):negatives.append((bound+1,3,7))
  if name.startswith("reuse"):negatives.append((1,4096,7))
  if name.startswith("mod_runtime"):negatives.append((1,7,0))
  for w in negatives:
   a=subprocess.run([orig],input=pack(*w),capture_output=True,timeout=30)
   b=subprocess.run([ordinary],input=pack(*w),capture_output=True,timeout=30)
   assert a.returncode!=0 and (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr),(name,a.returncode,b.returncode)
  meta={}
  for k in RIVALS:
   exe=work/k
   if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
   else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
   subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
   meta[k]={"argv":cmd,"sha256":sha(exe.read_bytes())}
  print("STC_S246_FAMILY",json.dumps({"name":name,"original_sha256":sha(original),"candidate_sha256":sha(candidate),"elf_sha256":sha(plain),"clock_sha256":sha(body),"rivals":meta}),flush=True)
  for w in final:
   assert len(w)==inputs;data=pack(*w);want=pack(oracle(name,w))
   for k,path in paths.items():assert call(path,data,True)[0]==want,(name,k,w);checks+=1
  for pos in (4,3,5):
   w=final[pos];data=pack(*w);want=pack(oracle(name,w));raw={k:[] for k in paths}
   for j in range(106):
    order=list(paths);rng.shuffle(order)
    for k in order:
     got,ns=call(paths[k],data,True);assert got==want,(name,k,pos)
     if j>=5:raw[k].append(ns)
   body={k:stats(v) for k,v in raw.items()};fast=min(RIVALS,key=lambda k:body[k]["median_ns"]);a=body["stc"]["median_ns"];b=body[fast]["median_ns"]
   print("STC_S246_SCORE",json.dumps({"name":name,"n":str(w[0]),"position":pos,"cpu":cpu(),"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"speedup":b/a,"fivefold":5*a<=b,"scope":"exact family candidate, not generic compiler"}),flush=True)
   profiles+=1;raw_count+=sum(len(v) for v in raw.values())
 print("STC_S246_ACCEPT",json.dumps({"lane":lane,"families":len(GROUPS[lane]),"oracle":checks,"profiles":profiles,"raw":raw_count,"runtime_C":False,"generic_rewrite":"OPEN","negative_scope":"per-family where applicable"}),flush=True)
