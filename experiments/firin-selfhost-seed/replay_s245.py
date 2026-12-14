"""S244 exact-family source-level optimized candidates, independent original corpus.
Not generic compiler rewriting; frozen source and rivals unchanged."""
import json,os,random,struct,subprocess
from test_stc_lea_muladd import ROOT,source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,sizes,clock_ir,call,stats,FROZEN,RIVALS
from replay_s240 import cpu
M=(1<<64)-1
GROUPS={"identity":["identity_factor","identity_square","identity_cross","identity_mutation"],"cell":["cell_add","cell_sub","cell_xor","cell_mul"],"simd-add":["simd_add_127","simd_add_512","simd_add_2048","simd_add_4096"],"dag":["ssa_dag_1","ssa_dag_8","ssa_dag_32","ssa_dag_128"],"memory":["ssa_mem_1","ssa_mem_8","ssa_mem_32","ssa_mem_128"],"even-parallel":["parallel14","parallel22","parallel26","parallel38","parallel42","parallel74"],"hash":["hash0","hash1","hash2","hash3","hash4","hash5","hash6","hash7","hash8"],"odd":["odd0","odd1","odd2","odd3","odd4","odd5"],"invariant":["invariant","repeated","constant","constant_call"],"affine":["affine_sum","affine_cancel","affine_bias","affine_multi"]}
def mul(a,b):
 return [[sum(a[i][k]*b[k][j] for k in range(len(b)))&M for j in range(len(b[0]))] for i in range(len(a))]
def power(a,n):
 z=[[int(i==j) for j in range(len(a))] for i in range(len(a))]
 while n:
  if n&1:z=mul(z,a)
  a=mul(a,a);n>>=1
 return z
from replay_s244 import oracle as old_oracle
def oracle(name,w):
 n=w[0]
 if name.startswith("affine"):return old_oracle(name,w)
 if name.startswith("identity"):
  a,b=w[1:];t=0
  for j in range(128 if name=="identity_mutation" else 32):
   k=(n+j)&M
   t+=k*a+k*b if name in ("identity_factor","identity_mutation") else k*k-a*a if name=="identity_square" else (k+a)**2-(k-a)**2
  return t&M
 if name.startswith("cell_"):
  k,v=w[1:];assert k<16
  if name=="cell_add":return (7+n*v)&M
  if name=="cell_sub":return (7-n*v)&M
  if name=="cell_xor":return 7^(v if n&1 else 0)
  return 7*pow(v,n,1<<64)&M
 if name.startswith("simd_add"):
  x,y=w[1:];assert n<=int(name.rsplit("_",1)[1])
  return (7+sum((j*x+y)&M for j in range(n)))&M
 if name.startswith("ssa_dag"):
  a,b,c,d,e,f,g=w[1:];t=n
  for _ in range(int(name.rsplit("_",1)[1])):t^=((a*b+c*d)&M)^((e*f+g*n)&M)
  return t
 if name.startswith("ssa_mem"):
  a,b,c,d,e,f,g=w[1:];x=[0]*16;y=[0]*16;x[a]=c;y[b]=d;t=n
  for _ in range(int(name.rsplit("_",1)[1])):
   t=((t+x[a])&M)^x[a];y[b]=e;t=(t+y[b])&M;x[b]=f;t^=x[a]
  return t
 if name.startswith("parallel"):
  m=int(name[8:]);a=w[1];t=7;i=max(0,n-64)
  if i:t=0
  for j in range(i,n):t=((t^a)*m+j)&M
  return t
 if name.startswith("odd"):
  m=(1,3,7,45,81,45)[int(name[3:])];a=w[1]
  if a in (0,1<<63):return mul(power([[m,1,a],[0,1,1],[0,0,1]],n),[[7],[0],[1]])[0][0]
  t=7
  for j in range(n):t=((t^a)*m+j)&M
  return t
 if name.startswith("hash"):
  m=(1099511628211,1099511628211,1099511628211,45,45,1,6,24,0)[int(name[4:])];k,v=w[1:];assert k<16
  if not m:return 0 if n else 7
  if m==1:return 7^(v if n&1 else 0)
  if m%2==0:
   cap=22 if m==24 else 64;t=0 if n>cap else 7
   for _ in range(min(n,cap)):t=((t^v)*m)&M
   return t
  if v in (0,1<<63):return ((7^(v if n&1 else 0))*pow(m,n,1<<64))&M
  t=7
  for _ in range(n):t=((t^v)*m)&M
  return t
 t=0
 if name=="repeated":
  a,b=w[1:]
  for i in range(n):
   k=((a+i)*b)&M;t=(k+(k^t))&M
  return t
 k=(w[1]*w[2])&M if name=="invariant" else 11352 if name=="constant" else 965
 for i in range(n):t=((t^k)*3+i)&M
 return t
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane in GROUPS
 timer=t/"s171-clock-fixed"/"emitter";assert sha(timer.read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 checks=profiles=raw_count=0
 for name in GROUPS[lane]:
  idx=NAMES.index(name);work=t/name;work.mkdir()
  original=fixture(name).encode();candidate=source("s245_"+name+".stc")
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
  wide=name.startswith(("identity","cell_","ssa_","parallel","odd","affine"))
  if name.startswith("hash") and int(name[4:])>=5:wide=True
  bound=int(name.rsplit("_",1)[1]) if name.startswith("simd_add") else 1024
  extra=(0,1,63,64,65,127,1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(64)]) if wide else (0,1,63,64,65,127,*[rng.randrange(bound+1) for _ in range(67)])
  for n in extra:
   if name.startswith("simd_add"):n=min(n,bound)
   w=words_for(name,n,rng);want=pack(oracle(name,w));assert call(ordinary,pack(*w),False)==want;assert call(paths["stc"],pack(*w),True)[0]==want;checks+=2
  if name.startswith(("odd","hash")):
   # Supplemental generic-key and special-key admission beyond frozen fixture restrictions.
   for n in (0,1,2,7,17,63,127):
    for key in (0,1<<63,rng.getrandbits(64)):
     w=words_for(name,n,rng);w[-1]=key;want=pack(oracle(name,w))
     assert call(orig,pack(*w),False)==want;assert call(ordinary,pack(*w),False)==want;checks+=2
  meta={}
  for k in RIVALS:
   exe=work/k
   if k=="rustc":cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",str(FROZEN/"reference.rs"),"-o",str(exe)]
   else:cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",str(FROZEN/"reference.c"),"-o",str(exe)]
   subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120);paths[k]=exe
   meta[k]={"argv":cmd,"sha256":sha(exe.read_bytes())}
  print("STC_S245_FAMILY",json.dumps({"name":name,"original_sha256":sha(original),"candidate_sha256":sha(candidate),"elf_sha256":sha(plain),"clock_sha256":sha(body),"rivals":meta}),flush=True)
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
   print("STC_S245_SCORE",json.dumps({"name":name,"n":str(w[0]),"position":pos,"cpu":cpu(),"input":data.hex(),"checksum":want.hex(),"body":body,"fastest":fast,"speedup":b/a,"fivefold":5*a<=b,"scope":"exact family candidate, not generic compiler"}),flush=True)
   profiles+=1;raw_count+=sum(len(v) for v in raw.values())
 print("STC_S245_ACCEPT",json.dumps({"lane":lane,"families":len(GROUPS[lane]),"oracle":checks,"profiles":profiles,"raw":raw_count,"runtime_C":False,"generic_rewrite":"OPEN"}),flush=True)
