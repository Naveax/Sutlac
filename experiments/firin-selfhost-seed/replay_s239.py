"""S239: exact-source normalization fusion and same-boundary OP50 control."""
import json,random,statistics,struct,time,subprocess
from test_stc_lea_muladd import source,put,pack,parser,run
from replay_s233 import bounded,wide,payload,expected,execute,M
from replay_s238 import sha,gitblob,splice,lower,PINS,MARK
def norm_candidate(compiler,dedup):
 src=source("xor_s237_radix16.stc")
 assert gitblob(src)==PINS["xor_s237_radix16.stc"]
 lines=src.decode().splitlines();local={}
 for line in lines:
  if not line.startswith("let "):break
  name=line[4:].split("=")[0];assert name not in local;local[name]=len(local)
 assert len(local)==33
 a=src.index(b"set u=aa%4294967296\n");b=src.index(b"set nn=q\n",a)
 assert src.count(b"set u=aa%4294967296\n")==src.count(b"set nn=q\n")==1
 src=src[:a]+("set q="+str(MARK)+"\n").encode()+src[b:]
 marks={MARK:([(6,local[x]) for x in ("aa","nn","bb","mm")]+[(47,local["high"]),(8,local["q"])])}
 blocks=[]
 for value,parity in (("aa","shr64(nn,1)%2"),("bb","nn%2")):
  block=(f"if {value}<mm\nelse\nset rem={value}%mm\nif mm==9223372036854775808\nset p=p^({parity})\nelse\nif {value}%(mm+mm)!=rem\nset p=p^({parity})\nend\nend\nset {value}=rem\nend\n").encode()
  assert src.count(block)==2
  blocks.append(block)
 if dedup:
  first=b"if mode!=0\n"+b"".join(blocks)+b"end\nwhile 0<nn\n"
  assert src.count(first)==1
  src=src.replace(first,b"while 0<nn\n")
 for i,(value,parity) in enumerate((("aa","shr64(nn,1)%2"),("bb","nn%2"))):
  for j in range(1 if dedup else 2):
   mark=MARK+1+i*2+j
   replacement=(f"if {value}<mm\nelse\nset q={mark}\nset p=p^((q%2)*({parity}))\nset {value}=rem\nend\n").encode()
   src=src.replace(blocks[i],replacement,1)
   marks[mark]=[(1,0),(6,local[value]),(6,local["mm"]),(48,local["rem"]),(8,local["q"])]
  assert blocks[i] not in src
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);assert w[:3]==(0,0,0) and len(w)==4+2*w[3]
 ops=list(zip(w[4::2],w[5::2]))
 for i,line in enumerate(lines[:len(local)]):
  assert ops[2*i+1]==(7,i)
  assert ops[2*i]==((11,0) if line.endswith("=input64") else (1,int(line.split("=")[1])))
 edits=[]
 for mark,repl in marks.items():
  matches=[i for i in range(len(ops)-1) if ops[i:i+2]==[(1,mark),(8,local["q"])]]
  assert len(matches)==1 and sum(v==mark for _,v in ops)==1
  edits.append((matches[0],repl))
 for i,repl in sorted(edits,reverse=True):ir=splice(ir,i,i+2,repl)
 st,elf=run(compiler/"emitter",ir);assert st==0 and elf[:4]==b"\x7fELF"
 assert all(struct.pack("<Q",m) not in elf for m in marks)
 print("STC_S239_LOWER",json.dumps({"dedup":dedup,"op48_sites":len(marks)-1,"op47_sites":1,"ir_sha256":sha(ir),"elf_sha256":sha(elf),"bytes":len(elf)}),flush=True)
 return elf
def op50_control(compiler):
 src=b"let count=input64\nlet n=0\nlet x=0\nlet a=0\nwhile 0<count\nset n=input64\nset x=input64\nset a=input64\nwrite64 n\nset count=count-1\nend\nexit 0\n"
 st,ir=parser(compiler,src);assert st==0
 w=struct.unpack("<"+"Q"*(len(ir)//8),ir);ops=list(zip(w[4::2],w[5::2]))
 matches=[i for i in range(len(ops)-1) if ops[i:i+2]==[(6,1),(9,0)]]
 assert len(matches)==1
 i=matches[0];ir=splice(ir,i,i+1,[(6,1),(6,2),(6,3),(50,0)])
 st,elf=run(compiler/"emitter",ir);assert st==0
 return elf
def run_lane(lane,compiler,t,pows,gf2_oracle):
 assert lane=="norm"
 imgs={"fused":lower(compiler,"xor_s237_radix16.stc","fused"),"norm":norm_candidate(compiler,False),"dedup":norm_candidate(compiler,True),"op50":op50_control(compiler)}
 assert sha(imgs["fused"])=="728e02d6a925d5be4194a47ed2b21ef14ce872bf29d69ca4638da318fe0f26c4"
 paths={}
 for k,img in imgs.items():
  paths[k]=t/k;put(paths[k],img)
  print("STC_S239_ELF",json.dumps({"name":k,"bytes":len(img),"sha256":sha(img)}),flush=True)
 rng=random.Random(239)
 a,b=bounded(),wide()
 extra=sorted({(n,x,s&M) for n in (0,1,2,3,127,256,32749,1<<32,1<<63,M)
 for s in (0,1,M,2,22,1<<32,(1<<61)-1,1<<61,(1<<61)+1,(1<<62)-1,1<<62,(1<<62)+1,1<<63,0x9e3779b97f4a7c15)
 for x in (0,1,M,1<<63,rng.getrandbits(64))}|{tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(4096)})
 for cases in (a,b,extra):
  data=payload(cases);want=expected(cases)
  for k in ("norm","dedup"):
   for mode in range(6):execute(paths[k],pack(mode)+data,want)
  execute(paths["op50"],data,want)
 for k in ("norm","dedup"):
  q=subprocess.run([paths[k]],input=pack(6,0),capture_output=True,timeout=12)
  assert q.returncode==65 and not q.stdout and not q.stderr
 cpu=next((l.split(":",1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")),"unknown")
 print("STC_S239_ACCEPT",json.dumps({"rows":len(a)+len(b)+len(extra),"oracle":12*(len(a)+len(b)+len(extra)),"control_oracle":len(a)+len(b)+len(extra),"negative":2,"runtime_C":False,"cpu":cpu}),flush=True)
 for count in (256,4096):
  for n in (2,127,32749,1<<40,M):
   for stride in (1,22,1<<37,(1<<62)-1,0x9e3779b97f4a7c15,0xaaaaaaaaaaaaaaaa):
    rows=[(n,rng.getrandbits(64),stride) for _ in range(count)]
    data=payload(rows);want=expected(rows);raw={k:[] for k in paths}
    for round in range(9):
     order=list(raw);rng.shuffle(order)
     for k in order:
      start=time.perf_counter_ns();execute(paths[k],data if k=="op50" else pack(1)+data,want);elapsed=time.perf_counter_ns()-start
      if round>=2:raw[k].append(elapsed)
    med={k:statistics.median(v) for k,v in raw.items()}
    print("STC_S239_RAW",json.dumps({"n":str(n),"stride":hex(stride),"count":count,"scope":"cold batch including IO","cpu":cpu,"raw_ns":raw,"median_ns":med,"speedup":{k:med["fused"]/med[k] for k in ("norm","dedup","op50")}}),flush=True)
