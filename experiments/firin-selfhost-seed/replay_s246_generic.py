"""S246 native opt-in IR passes, no default driver integration.
Straight-line pass validates its complete restricted IR grammar; unknown bytes pass through.
Even recurrence pass matches the entire parser-derived shape except one multiplier literal."""
import json,os,random,struct,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run,compile_stc
from replay_s238 import sha
from replay_s242 import call
from replay_s240 import cpu
M=(1<<64)-1
def words(b):
 assert len(b)%8==0
 return list(struct.unpack("<"+"Q"*(len(b)//8),b))
def parse(c,s):
 st,ir=parser(c,s if isinstance(s,bytes) else s.encode());assert st==0
 return ir
def make(c,t,name,src):
 img=compile_stc(c,src);assert img==compile_stc(c,src)
 path=t/name;put(path,img);return path
def compare(c,t,ir,new,rows):
 st,img=run(c/"emitter",ir);assert st==0
 a=t/"original";put(a,img);st,img2=run(c/"emitter",new);assert st==0
 b=t/"optimized";put(b,img2)
 for inp,want in rows:
  assert call(a,inp,False)==want
  assert call(b,inp,False)==want
 return len(rows)*2,len(img),len(img2)
def passbytes(p,data):
 st,b=run(p,data);assert st==0
 return b
def straight(c,t):
 p=make(c,t,"straight-pass",source("rewrite_s246_straight.stc"))
 rng=random.Random(246);checks=changed=before=after=0
 for i in range(96):
  a,b,d=[rng.getrandbits(64) for _ in range(3)]
  src=f"let x=input64\nlet a={a}\nlet b={b}\nlet k=(a+b)*{d}\nlet y=0\nset y=(x+0)^k\nset a=x\nset b=a*1\nset y=(y^0)+b\nwrite64 y\nexit 0\n"
  ir=parse(c,src);new=passbytes(p,ir);assert len(new)<len(ir)
  assert passbytes(p,new)==new
  rows=[]
  for x in (0,1,M,1<<63,*[rng.getrandbits(64) for _ in range(12)]):
   k=((a+b)*d)&M;rows.append((pack(x),pack(((x^k)+x)&M)))
  n,s1,s2=compare(c,t,ir,new,rows);checks+=n;before+=s1;after+=s2;changed+=1
 # Unsupported modulo, arrays, functions, branches, shifts and truncated/oversized raw inputs.
 rejects=[parse(c,s) for s in ("let x=input64\nwrite64 x%0\nexit 0\n","array a[16]\nlet n=input64\nwrite64 a[n]\nexit 0\n","fn f(a)\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n","let n=input64\nwhile 0<n\nset n=n-1\nend\nwrite64 n\nexit 0\n","let n=input64\nwrite64 shr64(n,1)\nexit 0\n")]
 good=parse(c,"let x=input64\nwrite64 x+0\nexit 0\n");q=words(good)
 rejects.extend((b"",good[:-1],good+b"x",b"x"*16385,pack(0,0,0,1,2,0),pack(0,0,0,2,6,99,10,0),pack(*([1]+q[1:]))))
 for raw in rejects:assert passbytes(p,raw)==raw
 # Preserve input consumption and write order (not merely last checksum).
 ir=parse(c,"let x=input64\nlet y=1+2\nwrite64 y\nset y=input64\nwrite64 y+0\nwrite64 x\nexit 0\n")
 new=passbytes(p,ir);assert len(new)<len(ir)
 for data in (pack(4,5),pack(0,M),pack(1),b""):
  st,a=run(c/"emitter",ir);assert st==0;pa=t/"ordered-a";put(pa,a)
  st,b=run(c/"emitter",new);assert st==0;pb=t/"ordered-b";put(pb,b)
  assert run(pa,data)==run(pb,data);checks+=1
 print("STC_S246_GENERIC_ACCEPT",json.dumps({"kind":"straight","cpu":cpu(),"rewritten_programs":changed+1,"oracle":checks,"fallback":len(rejects),"elf_bytes_before":before,"elf_bytes_after":after,"native_rule_sha256":sha(p.read_bytes()),"default_pipeline":"OPEN"}),flush=True)
def loop(m,cap=None,names=("n","a","i","t")):
 n,a,i,t=names
 s=f"let {n}=input64\nlet {a}=input64\nlet {i}=0\nlet {t}=7\n"
 if cap is not None:s+=f"if {cap}<{n}\nset {i}={n}-{cap}\nset {t}=0\nend\n"
 return s+f"while {i}<{n}\nset {t}=({t}^{a})*{m}+{i}\nset {i}={i}+1\nend\nwrite64 {t}\nexit 0\n"
def suffix(m):
 return 1 if m==0 else (64+(m&-m).bit_length()-2)//((m&-m).bit_length()-1)
def model(n,a,m):
 cap=suffix(m);i=max(0,n-cap);t=0 if i else 7
 while i<n:t=((t^a)*m+i)&M;i+=1
 return t
def even(c,t):
 marker=0x246123456789abc2;capmark=0x246123456789abd0
 a=words(parse(c,loop(marker)));b=words(parse(c,loop(marker,capmark)))
 assert a[:3]==b[:3]==[0,0,0] and len(a)==4+2*a[3] and len(b)==4+2*b[3] and len(a)<=128 and len(b)<=128
 assert a.count(marker)==b.count(marker)==1 and b.count(capmark)==2
 pm=a.index(marker);rm=b.index(marker);cp=b.index(capmark);cq=b.index(capmark,cp+1)
 assert all(x%2==1 and x>=5 for x in (pm,rm,cp,cq))
 assert a[pm-1]==1 and all(b[i-1]==1 for i in (rm,cp,cq))
 src=source("rewrite_s246_even_template.stc")
 for key,v in (("pn",len(a)),("rn",len(b)),("pm",pm),("rm",rm),("cp",cp),("cq",cq)):
  old=f"let {key}=0\n".encode();assert src.count(old)==1;src=src.replace(old,f"let {key}={v}\n".encode())
 for key,values in (("pat",a),("repl",b)):
  old=f"set {key}[0]=0\n".encode();assert src.count(old)==1
  src=src.replace(old,"".join(f"set {key}[{i}]={v}\n" for i,v in enumerate(values)).encode())
 p=make(c,t,"even-pass",src)
 rng=random.Random(246);checks=changed=0;fallback=0
 ms=[0,2,4,6,8,14,22,26,38,42,74,1<<63,M-1,*[rng.getrandbits(64)&(M-1) for _ in range(32)]]
 for m in ms:
  ir=parse(c,loop(m));assert parse(c,loop(m,names=("count","key","index","state")))==ir
  new=passbytes(p,ir);assert new==parse(c,loop(m,suffix(m))) and new!=ir
  assert passbytes(p,new)==new
  rows=[]
  for n in (0,1,2,7,63,64,65,127,1024):
   x=rng.getrandbits(64);v=7
   for i in range(n):v=((v^x)*m+i)&M
   assert model(n,x,m)==v;rows.append((pack(n,x),pack(v)))
  got,_,_=compare(c,t,ir,new,rows);checks+=got
  st,img=run(c/"emitter",new);assert st==0;path=t/"large";put(path,img)
  for n in (1<<32,1<<63,M,*[rng.getrandbits(64) for _ in range(16)]):
   x=rng.getrandbits(64);assert call(path,pack(n,x),False)==pack(model(n,x,m));checks+=1
  changed+=1
 for m in (1,3,7,45,M):
  ir=parse(c,loop(m));assert passbytes(p,ir)==ir;fallback+=1
 ir=parse(c,loop(14));q=words(ir)
 variants=[ir[:-1],ir+b"x",b"z"*2049,parse(c,loop(14).replace("let t=7","let t=9")),parse(c,loop(14).replace("+i\n","+(i+1)\n")),parse(c,loop(14).replace("write64 t","write64 a"))]
 # Every single-word mutation outside the literal slot must fail closed.
 for i in range(len(q)):
  if i==pm:continue
  mutated=q[:];mutated[i]^=1;variants.append(pack(*mutated))
 for raw in variants:assert passbytes(p,raw)==raw;fallback+=1
 print("STC_S246_GENERIC_ACCEPT",json.dumps({"kind":"even","cpu":cpu(),"rewritten_programs":changed,"oracle":checks,"fallback":fallback,"native_rule_sha256":sha(p.read_bytes()),"template_sha256":sha(pack(*a)),"replacement_template_sha256":sha(pack(*b)),"default_pipeline":"OPEN"}),flush=True)
