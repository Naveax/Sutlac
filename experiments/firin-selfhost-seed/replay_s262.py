"""S261 native frontend IR admission for one fully initialized immutable array.
The pass is conservative; production callers validate original IR with ordinary emitter.
No Python rewriting during compilation. Existing S260 emitter pins retained.
"""
import json,random,struct,subprocess,os,shutil
from test_stc_lea_muladd import ROOT,source,put,parser,run,compile_stc,pack
from replay_s233 import execute,M
from replay_s238 import sha
from replay_s240 import cpu,emit_block
from replay_s246_generic import parse,make,passbytes,words,loop,model
from replay_s260 import build,strip_init,static_ir,check_elf
from replay_s259 import candidate,historical
from replay_s258 import build_rule
from replay_s256 import block_for
from replay_s247 import build_even
from replay_s250 import build_ssa
from replay_s242 import split
PIN="926e8af085df37ca9655bcb9c5415eef51117958d258cd2829c01275b9d1f7b5"
def components(c,t):
 opt=make(c,t,"constpass",source("rewrite_s261_const.stc"))
 em=build(c,t);assert sha(em.read_bytes())==PIN
 return opt,em
def hoist(src):
 stripped,vals=strip_init(src)
 # all locals are initialized by one literal or input before the initializer
 lines=stripped.splitlines(keepends=True);j=1
 while lines[j].startswith(b"let "):j+=1
 init=b"".join(f"set coef[{i}]={v}\n".encode() for i,v in enumerate(vals))
 return b"".join(lines[:j])+init+b"".join(lines[j:]),stripped,vals
def verify(c,t,pows,oracle,radix,two):
 opt,em=components(c,t)
 src,plain,vals=hoist(candidate(radix,two))
 ir=parse(c,src);p=parse(c,plain)
 expected=static_ir(p,{0:vals});new=passbytes(opt,ir)
 assert new==expected and passbytes(opt,new)==new
 st,img=run(em,new);assert st==0;check_elf(img,vals)
 path=t/"native";put(path,img)
 st,img0=run(c/"emitter",ir);assert st==0
 orig=t/"original";put(orig,img0)
 rng=random.Random(261);rows=historical(rng)
 for n,i,x in rows:execute(path,pack(n,i,x),pack(oracle(pows,max(0,n-i),x)))
 for n,i,x in rows[:128]:execute(orig,pack(n,i,x),pack(oracle(pows,max(0,n-i),x)))
 # Independent generated ordinary source shapes, randomized data and variable array index.
 checks=0;changed=0;fallback=0
 for j in range(48):
  size=(1,2,3,7,16,31,64,127)[j%8]
  values=[rng.getrandbits(64) for _ in range(size)]
  prefix=f"array a[{size}]\narray b[4]\nlet index=input64\nlet x=0\n"
  init="".join(f"set a[{i}]={v}\n" for i,v in enumerate(values))
  body="set b[0]=7\nif index<"+str(size)+"\nset x=a[index]\nelse\nset x=0\nend\nwrite64 x^b[0]\nexit 0\n"
  old=parse(c,prefix+init+body);new=passbytes(opt,old)
  assert new!=old and new==static_ir(parse(c,prefix+body),{0:values})
  assert passbytes(opt,new)==new
  st,e=run(em,new);assert st==0;check_elf(e,values);q=t/"generic";put(q,e)
  st,e0=run(c/"emitter",old);assert st==0;z=t/"generic-control";put(z,e0)
  for k in (0,size-1,size,M,rng.randrange(size)):
   want=pack((values[k] if k<size else 0)^7)
   execute(q,pack(k),want);execute(z,pack(k),want);checks+=2
  changed+=1
  for s in (prefix+init+body.replace("set b[0]=7","set a[0]=7\nset b[0]=7"),prefix+init.replace("set a[0]","set a[index]",1)+body,prefix+"if index==0\n"+init+"end\n"+body,prefix+init[init.index("\n")+1:]+body):
   raw=parse(c,s);assert passbytes(opt,raw)==raw;fallback+=1
 # Nonzero target array, mutable neighbour and nontrivial branch relocation.
 text="array b[2]\narray a[3]\nlet k=input64\nset a[0]=11\nset a[1]=22\nset a[2]=33\nset b[0]=7\nwhile 3<k\nset k=k-1\nend\nwrite64 a[k]^b[0]\nexit 0\n"
 raw=parse(c,text);new=passbytes(opt,raw);assert new!=raw
 st,e=run(em,new);assert st==0;check_elf(e,[11,22,33]);q=t/"second-array";put(q,e)
 for k in range(3):execute(q,pack(k),pack([11,22,33][k]^7));checks+=1
 assert run(q,pack(3))==(76,b"")
 # Malformed/truncated, unsupported function, read-before-initializer, prior write and branch into init.
 good=parse(c,"array a[2]\nlet x=input64\nset a[0]=5\nset a[1]=7\nwrite64 a[x]\nexit 0\n")
 prefix,base,ops=split(good);assert base==0
 rejects=[b"",good[:-1],good+b"x",b"x"*131073,pack(1,0,0,0,1,10,0),
          parse(c,"array a[2]\nlet x=input64\nwrite64 a[x]\nset a[0]=5\nset a[1]=7\nexit 0\n"),
          parse(c,"fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n")]
 rejected_status,rejected_bytes=parser(c,"array a[2]\nfn f(x)\nreturn x+1\nend\nlet x=input64\nset a[0]=5\nset a[1]=7\nwrite64 a[x]\nexit 0\n".encode())
 assert rejected_status!=0
 # Also exercise the nf != 0 guard with array metadata attached to valid function IR.
 function_ir=rejects[-1];fw=words(function_ir);assert fw[0]==0 and fw[1]>0
 rejects.append(pack(1,2,*fw[1:]))
 for target in (0,2,3,M):
  badops=ops[:-2]+[(16,target)]+ops[-2:]
  rejects.append(pack(*prefix,0,len(badops),*(v for pair in badops for v in pair)))
 for raw in rejects:assert passbytes(opt,raw)==raw;fallback+=1
 print("STC_S262_REPAIR_ACCEPT",json.dumps({"lane":"native-rule","cpu":cpu(),"radix":radix,"mul2":two,"oracle":len(rows)+128+checks,"historical":len(rows),"new_generic_shapes":changed+1,"fallback":fallback,"elf_bytes_before":len(img0),"elf_bytes_after":len(img),"exact_s260_ir":True,"pass_sha256":sha(opt.read_bytes()),"elf_sha256":sha(img),"frontend":"unchanged S261 native STC IR pass","parser_reject":1}),flush=True)

def multi(c,t,pows,oracle):
 opt=make(c,t,"multi",source("rewrite_s262_multi_const.stc"))
 em=build(c,t);assert sha(em.read_bytes())==PIN
 rng=random.Random(262);checks=changed=fallback=negative=0
 def comp(src,plain,tables):
  nonlocal changed
  ir=parse(c,src);new=passbytes(opt,ir)
  assert new!=ir and new==static_ir(parse(c,plain),tables)
  assert passbytes(opt,new)==new
  st,e0=run(c/"emitter",ir);assert st==0
  st,e=run(em,new);assert st==0
  check_elf(e,[v for k in sorted(tables) for v in tables[k]])
  a=t/"before";b=t/"after";put(a,e0);put(b,e);changed+=1
  return a,b,ir
 for k in range(96):
  n=2+k%3;names="abcd"[:n];sizes=[rng.randrange(2,48) for _ in names]
  values=[[rng.getrandbits(64) for _ in range(size)] for size in sizes]
  prefix="".join(f"array {name}[{size}]\n" for name,size in zip(names,sizes))+"array mutable[3]\nlet i=input64\nlet x=0\n"
  order=list(range(n));rng.shuffle(order)
  blocks=["".join(f"set {name}[{j}]={v}\n" for j,v in enumerate(vals)) for name,vals in zip(names,values)]
  init="".join(blocks[j] for j in order)
  body="set mutable[0]=17\nif i==0\nset x=19\nelse\nset x=23\nend\n"
  body+="".join(f"set x=x^{name}[i%{size}]\n" for name,size in zip(names,sizes))
  body+="write64 x^mutable[0]\nexit 0\n"
  a,b,ir=comp(prefix+init+body,prefix+body,dict(enumerate(values)))
  for i in (0,1,2,63,M,*[rng.getrandbits(64) for _ in range(8)]):
   v=(19 if i==0 else 23)^17
   for size,vals in zip(sizes,values):v^=vals[i%size]
   for path in (a,b):execute(path,pack(i),pack(v));checks+=1
  # A later write to any admitted immutable array rejects the entire transformation.
  for j in range(n):
   raw=parse(c,prefix+init+f"set {names[j]}[0]=7\n"+body)
   assert passbytes(opt,raw)==raw;fallback+=1
  # Guard against entry into removed initialization from suffix.
  pre,base,ops=split(ir);assert base==0
  for target in (0,4,5,M):
   bad=ops[:-2]+[(16,target)]+ops[-2:]
   raw=pack(*pre,0,len(bad),*(v for pair in bad for v in pair))
   assert passbytes(opt,raw)==raw;fallback+=1
 # Partial second initialization remains mutable; only the first can be hoisted.
 prefix="array a[2]\narray b[3]\nlet i=input64\n"
 full="set a[0]=11\nset a[1]=22\n";body="set b[0]=7\nset b[1]=9\nwrite64 a[i]^b[0]\nexit 0\n"
 a,b,_=comp(prefix+full+body,prefix+body,{0:[11,22]})
 for i in (0,1,2,M):
  want=(0,pack([11,22][i]^7)) if i<2 else (76,b"")
  for path in (a,b):assert run(path,pack(i))==want;checks+=1
 # 16 arrays, permuted initialization, maximum descriptor count; no writes after prefix.
 names=[f"a{j}" for j in range(16)]
 prefix="".join(f"array {name}[2]\n" for name in names)+"let i=input64\nlet x=0\n"
 values=[[rng.getrandbits(64),rng.getrandbits(64)] for _ in names];order=list(range(16));rng.shuffle(order)
 init="".join(f"set {names[j]}[0]={values[j][0]}\nset {names[j]}[1]={values[j][1]}\n" for j in order)
 body="".join(f"set x=x^{name}[i]\n" for name in names)+"write64 x\nexit 0\n"
 a,b,raw=comp(prefix+init+body,prefix+body,dict(enumerate(values)))
 for i in (0,1,2,M):
  v=0
  if i<2:
   for vals in values:v^=vals[i]
  want=(0,pack(v)) if i<2 else (76,b"")
  for path in (a,b):assert run(path,pack(i))==want;checks+=1
 for rejected in (b"",raw[:-1],raw+b"x",b"x"*131073,pack(M),pack(1,M,0,0,1,10,0)):
  assert passbytes(opt,rejected)==rejected;fallback+=1
 # Explicit dynamic index, conditional initializer, read-before-write, duplicate write.
 for text in ("array a[2]\nlet i=input64\nset a[i]=1\nset a[1]=2\nwrite64 a[i]\nexit 0\n",
              "array a[2]\nlet i=input64\nif i==0\nset a[0]=1\nset a[1]=2\nend\nwrite64 a[i]\nexit 0\n",
              "array a[2]\nlet i=input64\nwrite64 a[i]\nset a[0]=1\nset a[1]=2\nexit 0\n",
              "array a[2]\nlet i=input64\nset a[0]=1\nset a[1]=2\nset a[0]=3\nwrite64 a[i]\nexit 0\n"):
  v=parse(c,text);assert passbytes(opt,v)==v;fallback+=1
 print("STC_S262_MULTI_ACCEPT",json.dumps({"cpu":cpu(),"oracle":checks,"rewritten_shapes":changed,"fallback":fallback,"pass_sha256":sha(opt.read_bytes()),"scope":"multiple complete contiguous literal array initializers; CLI not yet routed","runtime_C":False}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="multi":multi(c,t,pows,oracle)
 else:
  _,radix,two=lane.split("-");verify(c,t,pows,oracle,int(radix),int(two))
