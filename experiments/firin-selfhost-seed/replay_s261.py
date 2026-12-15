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
          parse(c,"array a[2]\nfn f(x)\nreturn x+1\nend\nlet x=input64\nset a[0]=5\nset a[1]=7\nwrite64 a[x]\nexit 0\n")]
 for target in (0,2,3,M):
  badops=ops[:-2]+[(16,target)]+ops[-2:]
  rejects.append(pack(*prefix,0,len(badops),*(v for pair in badops for v in pair)))
 for raw in rejects:assert passbytes(opt,raw)==raw;fallback+=1
 print("STC_S261_ACCEPT",json.dumps({"lane":"native-rule","cpu":cpu(),"radix":radix,"mul2":two,"oracle":len(rows)+128+checks,"historical":len(rows),"new_generic_shapes":changed+1,"fallback":fallback,"elf_bytes_before":len(img0),"elf_bytes_after":len(img),"exact_s260_ir":True,"pass_sha256":sha(opt.read_bytes()),"elf_sha256":sha(img),"frontend":"native STC IR pass"}),flush=True)
def pipeline(c,t,pows,oracle):
 from test_v108 import source as gfsource
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 build_rule(c,bundle);block=block_for(t,0,1);gf=emit_block(c,t,"gf2",block);shutil.copy2(gf,bundle/"gf2emitter")
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"));build_even(c,bundle);build_ssa(c,bundle)
 opt,em=components(c,bundle);em.rename(bundle/"constemitter")
 names=("lexer","parser","gf2","ssa","straight","even","emitter","gf2emitter","constpass","constemitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 src=t/"source with spaces.stc";out=t/"native output";drv=ROOT/"sutlac-opt-s261.sh"
 def cmd(digest=pin):return ["/bin/bash",drv,bundle,src,out,digest]
 def comp(status=0,digest=pin):
  q=subprocess.run(cmd(digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and out.stat().st_mode&0o777==0o700
 rng=random.Random(261);checks=admitted=0
 for size in (1,3,16,127):
  vals=[rng.getrandbits(64) for _ in range(size)]
  prefix=f"array a[{size}]\nlet i=input64\n"
  init="".join(f"set a[{j}]={v}\n" for j,v in enumerate(vals))
  text=prefix+init+"write64 a[i]\nexit 0\n"
  src.write_text(text);out.unlink(missing_ok=True);comp()
  check_elf(out.read_bytes(),vals);admitted+=1
  for i,v in enumerate(vals):execute(out,pack(i),pack(v));checks+=1
  assert run(out,pack(size))==(76,b"")
  src.write_text(text.replace("write64 a[i]","set a[0]=9\nwrite64 a[i]"));out.unlink();comp()
  assert run(out,pack(0))==(0,pack(9));checks+=1
 # Existing routes remain working and isolated.
 for multi in (False,True):
  src.write_text(gfsource(multi));out.unlink();comp();assert out.read_bytes().count(block)==1
  n=1<<63;i=1;x=123;want=pack(oracle(pows,n-i,x))
  if multi:want+=pack(n)
  execute(out,pack(n,i,x),want);checks+=1
 src.write_text(loop(38));out.unlink();comp();execute(out,pack(M,17),pack(model(M,17,38)));checks+=1
 out.unlink();src.write_text("array a[1]\nlet i=input64\nset a[0]=7\nwrite64 a[i]\nexit 0\n")
 comp(65,"0"*64);assert not out.exists()
 for name in ("constpass","constemitter"):
  f=bundle/name;before=f.read_bytes();f.write_bytes(before+b"x");comp(65);assert not out.exists();f.write_bytes(before)
 f=bundle/"constemitter";f.rename(bundle/"missing");comp(66);assert not out.exists();(bundle/"missing").rename(f)
 out.write_bytes(b"keep");comp(73);assert out.read_bytes()==b"keep";out.unlink()
 a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 a.communicate(timeout=120);b.communicate(timeout=120)
 assert sorted([a.returncode,b.returncode])==[0,73];execute(out,pack(0),pack(7));checks+=1
 print("STC_S261_ACCEPT",json.dumps({"lane":"pipeline","cpu":cpu(),"oracle":checks,"admitted":admitted,"negative_and_race":10,"manifest_sha256":pin,"python_at_compile_time":False,"default_pipeline":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 if lane=="pipeline":pipeline(c,t,pows,oracle)
 else:
  _,radix,two=lane.split("-");verify(c,t,pows,oracle,int(radix),int(two))
