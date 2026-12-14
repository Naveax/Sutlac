"""S244 exact-family source-level optimized candidates, independent original corpus.
Not generic compiler rewriting; frozen source and rivals unchanged."""
import json,os,random,struct,subprocess
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
M=(1<<64)-1
GROUPS={"array":["array"],"array-state":["array_state"],"fib":["fib_compact"],"coupled":["coupled_compact"],"affine":["affine_sum","affine_cancel","affine_bias","affine_multi"],"cfg":["cfg_loop","cfg_backedge"],"even":["dep0","dep2","dep4","dep8","dep6","dep10","dep12","dep16","dep24","dep256","dep65536","dep4294967296","dep9223372036854775808","dep18446744073709551614"]}
def mul(a,b):
 return [[sum(a[i][k]*b[k][j] for k in range(len(b)))&M for j in range(len(b[0]))] for i in range(len(a))]
def power(a,n):
 z=[[int(i==j) for j in range(len(a))] for i in range(len(a))]
 while n:
  if n&1:z=mul(z,a)
  a=mul(a,a);n>>=1
 return z
def oracle(name,w):
 n=w[0]
 if name in ("array","array_state"):
  # Independent matrix on aggregate sum, round, total, constant.
  a=power([[3,4096,0,0],[0,1,0,1],[3,4096,1,0],[0,0,0,1]],n)
  initial=3*4096*4095//2+4096*n;t=mul(a,[[initial],[0],[0],[1]])[2][0]
  if name=="array_state":
   p=power([[3,1,0],[0,1,1],[0,0,1]],n)
   for i in range(4096):t=((t^((p[0][0]*(3*i+n)+p[0][2])&M))*1099511628211)&M
  return t
 if name in ("fib_compact","coupled_compact"):
  a,b=w[1:]
  mat=[[1,1,0],[1,0,0],[0,0,1]] if name=="fib_compact" else [[3,1,7],[3,6,7],[0,0,1]]
  return mul(power(mat,n),[[a],[b],[1]])[0][0]
 a=w[1]
 if name.startswith("affine"):
  m,b={"affine_sum":(10,0),"affine_cancel":(0,0),"affine_bias":(30,-2),"affine_multi":(5,0)}[name]
  return mul(power([[m,b],[0,1]],n),[[a],[1]])[0][0]
 if name=="cfg_loop":return (7+8*n*a)&M
 if name=="cfg_backedge":return ((7+a)*pow(19,8*n-1,1<<64))&M if n else 7
 m=int(name[3:]);t=7
 if not m:return n-1 if n else 7
 cap=(64+(m&-m).bit_length()-2)//((m&-m).bit_length()-1)
 i=max(0,n-cap)
 if i:t=0
 for j in range(i,n):t=((t^a)*m+j)&M
 return t
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane in GROUPS
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 checks=profiles=raw_count=0
 for name in GROUPS[lane]:
  idx=NAMES.index(name);work=t/name;work.mkdir()
  original=fixture(name).encode();candidate=source("s244_"+name+".stc")
  st,ir=parser(compiler,candidate);assert st==0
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
  for n in (0,1,63,64,65,127,1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(64)]):
   w=words_for(name,n,rng);want=pack(oracle(name,w));assert call(ordinary,pack(*w),False)==want;assert call(paths["stc"],pack(*w),True)[0]==want;checks+=2
  meta={}
  for k in RIVALS:
   exe=work/k
   if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
   else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
   subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
   meta[k]={"argv":cmd,"sha256":sha(exe.read_bytes())}
  print("STC_S244_FAMILY",json.dumps({"name":name,"original_sha256":sha(original),"candidate_sha256":sha(candidate),"elf_sha256":sha(plain),"clock_sha256":sha(body),"rivals":meta}),flush=True)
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
   print("STC_S244_SCORE",json.dumps({"name":name,"n":str(w[0]),"position":pos,"cpu":cpu(),"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"speedup":b/a,"fivefold":5*a<=b,"scope":"exact family candidate, not generic compiler"}),flush=True)
   profiles+=1;raw_count+=sum(len(v) for v in raw.values())
 print("STC_S244_ACCEPT",json.dumps({"lane":lane,"families":len(GROUPS[lane]),"oracle":checks,"profiles":profiles,"raw":raw_count,"runtime_C":False,"generic_rewrite":"OPEN"}),flush=True)
