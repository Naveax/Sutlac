"""S268 native two-rule bank: exact full IR equality, ambiguous match fails closed.
Python only provisions trusted static table bytes and independent verification."""
import json,random,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run
from replay_s238 import sha,gitblob
from replay_s242 import NAMES,fixture,words_for,call,FROZEN
from replay_s240 import cpu
from replay_s246_generic import parse,make,passbytes,words
from replay_s267 import oracle,historical,REUSED
M=(1<<64)-1
BANK=["cell_add","cell_sub","cell_xor","affine_sum","affine_bias","affine_multi","cfg_backedge","coupled_compact","odd0","hash5","invariant","repeated","affine_cancel","cfg_loop","fib_compact"]
def candidate(n):
 return source(historical(n)+"_"+n+".stc") if n in REUSED else source("s267_"+n+".stc")
def compile_bank(c,t,name,pairs):
 a,b=[words(x[0]) for x in pairs];u,v=[words(x[1]) for x in pairs]
 assert min(len(a),len(b),len(u),len(v))>0 and len(a)+len(b)<=1024 and len(u)+len(v)<=1024
 src=source("rewrite_s268_bank_template.stc")
 for key,val in (("pn0",len(a)),("pn1",len(b)),("rn0",len(u)),("rn1",len(v))):
  old=f"let {key}=0\n".encode();assert src.count(old)==1
  src=src.replace(old,f"let {key}={val}\n".encode())
 for key,seq in (("pat",a+b),("repl",u+v)):
  old=f"set {key}[0]=0\n".encode();assert src.count(old)==1
  src=src.replace(old,"".join(f"set {key}[{i}]={val}\n" for i,val in enumerate(seq)).encode())
 return make(c,t,name,src)
def resolve(pairs,raw):
 found=[b for a,b in pairs if raw==a]
 return found[0] if len(found)==1 else raw
def run_lane(lane,c,t,pows,gf2_oracle):
 shard=int(lane.split("-")[1]);assert 0<=shard<len(BANK)
 names=[BANK[shard],BANK[(shard+1)%len(BANK)]]
 assert gitblob((FROZEN/"fixtures.py").read_bytes())=="0e08283da79c942eaf6d52a76bfb2d496096916d"
 pairs=[(parse(c,fixture(n).encode()),parse(c,candidate(n))) for n in names]
 assert pairs[0][0]!=pairs[1][0]
 assert all(a!=b for a,b in pairs)
 exe=compile_bank(c,t,"bank",pairs)
 checks=negative=routes=0
 for i,(name,(a,b)) in enumerate(zip(names,pairs)):
  after=passbytes(exe,a);assert after==b;routes+=1
  assert passbytes(exe,b)==resolve(pairs,b)
  st,img=run(c/"emitter",after);assert st==0
  p=t/f"native-{i}";put(p,img)
  rng=random.Random(268000+shard*2+i)
  for n in (0,1,3,7,63,64,65,127,*[rng.randrange(257) for _ in range(24)]):
   w=words_for(name,n,rng);want=pack(oracle(name,w))
   assert call(p,pack(*w),False)==want,(name,w);checks+=1
  q=words(a)
  for k in range(len(q)):
   mut=q[:];mut[k]^=1;raw=pack(*mut)
   expected=resolve(pairs,raw);assert passbytes(exe,raw)==expected
   if expected==raw:negative+=1
   else:routes+=1
  for raw in (a[:-1],a+b"x",a+b,a[:len(a)//2],b"",b"x"*8192,b"x"*8193):
   assert resolve(pairs,raw)==raw and passbytes(exe,raw)==raw;negative+=1
 # Duplicate patterns (even identical replacements) and conflicting
 # replacements must never be selected by precedence.
 ambiguous=[pairs[0],(pairs[0][0],pairs[1][1])]
 for j,pair in enumerate((ambiguous,[pairs[0],pairs[0]])):
  reject=compile_bank(c,t,f"ambiguous-{j}",pair)
  for a in (pairs[0][0],pairs[1][0],b"x"*8193):
   assert passbytes(reject,a)==a;negative+=1
 print("STC_S268_BANK_ACCEPT",json.dumps({"shard":shard,"families":names,"cpu":cpu(),"oracle":checks,"fallback":negative,"routes":routes,"bank_sha256":sha(exe.read_bytes()),"bank_bytes":exe.stat().st_size,"pairs":[{"input":sha(a),"output":sha(b)} for a,b in pairs],"default_pipeline":"OPEN","runtime_C":False}),flush=True)
