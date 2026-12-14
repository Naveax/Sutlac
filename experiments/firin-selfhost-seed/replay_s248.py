"""S248 only the failed pipeline lanes; native packed lexer frame."""
from replay_s247 import *
def pipeline(c,t):
 bundle=t/"bundle";bundle.mkdir()
 for k in ("lexer","parser","emitter"):shutil.copy2(c/k,bundle/k)
 make(c,bundle,"straight",source("rewrite_s246_straight.stc"))
 build_even(c,bundle)
 names=("lexer","parser","straight","even","emitter")
 manifest="".join(sha((bundle/k).read_bytes())+"  "+k+"\n" for k in names).encode()
 (bundle/"SHA256SUMS").write_bytes(manifest);pin=sha(manifest)
 driver=ROOT/"sutlac-opt-s248.sh";src=t/"program with spaces.stc";out=t/"native output"
 def cmd(path=out,digest=pin):return ["/bin/bash",driver,bundle,src,path,digest]
 def compile_status(status=0,path=out,digest=pin):
  q=subprocess.run(cmd(path,digest),capture_output=True,timeout=120)
  assert q.returncode==status and not q.stdout,(q.returncode,q.stderr)
  if status==0:assert not q.stderr and path.stat().st_mode&0o777==0o700
  return q
 checks=rewrites=unchanged=negatives=0;rng=random.Random(247)
 cases=[]
 for m in (0,2,6,14,22,74,1<<63,M-1):
  rows=[((n,rng.getrandbits(64)),None) for n in (0,1,64,127,32749,1<<63,M)]
  cases.append((loop(m).encode(),[(pack(n,a),pack(model(n,a,m))) for (n,a),_ in rows],True))
 for _ in range(12):
  a,b=rng.getrandbits(64),rng.getrandbits(64)
  text=f"let x=input64\nlet a={a}\nlet b={b}\nlet z=a*b\nwrite64 (x+0)^z\nexit 0\n".encode()
  cases.append((text,[(pack(x),pack(x^((a*b)&M))) for x in (0,M,rng.getrandbits(64))],True))
 for m in (1,3,45):
  cases.append((loop(m).encode(),[(pack(0,7),pack(7))],False))
 cases.append((b"let x=input64\nwrite64 x%0\nexit 0\n",[],False))
 cases.append((b"array a[16]\nlet x=input64\nset a[0]=x\nwrite64 a[0]\nexit 0\n",[(pack(7),pack(7))],False))
 for text,rows,changed in cases:
  src.write_bytes(text);out.unlink(missing_ok=True)
  print('STC_S248_CASE',json.dumps({'sha256':sha(text),'length':len(text),'changed':changed}),flush=True)
  compile_status()
  st,ir=parser(c,text);assert st==0
  st,plain=run(c/"emitter",ir);assert st==0
  assert (out.read_bytes()!=plain)==changed
  if changed:rewrites+=1
  else:unchanged+=1
  for inp,want in rows:assert run(out,inp)==(0,want);checks+=1
  if b"%0" in text:assert run(out,pack(7))==(75,b"");checks+=1
 out.unlink(missing_ok=True);src.write_bytes(b"let x=bad\nexit 0\n")
 compile_status(65);assert not out.exists();negatives+=1
 src.write_bytes(b"exit 0\n");compile_status(65,digest="0"*64);assert not out.exists();negatives+=1
 old=(bundle/"straight").read_bytes();(bundle/"straight").write_bytes(old+b"x")
 compile_status(65);assert not out.exists();negatives+=1
 (bundle/"straight").write_bytes(old)
 out.write_bytes(b"preserve");compile_status(73);assert out.read_bytes()==b"preserve";out.unlink();negatives+=1
 a=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 a.communicate(timeout=120);b.communicate(timeout=120)
 assert sorted([a.returncode,b.returncode])==[0,73];assert run(out,b"")== (0,b"")
 assert not list(t.glob(".sutlac-bootstrap.*"));negatives+=1
 print("STC_S248_PIPELINE_ACCEPT",json.dumps({"cpu":cpu(),"rewritten_programs":rewrites,"byte_equal_fallback":unchanged,"oracle":checks,"negative_and_race":negatives,"manifest_sha256":pin,"python_at_compile_time":False,"default_pipeline":"OPEN","single_executable_driver":"OPEN"}),flush=True)
def run_lane(lane,c,t,pows,oracle):
 assert lane=="pipeline"
 pipeline(c,t)
