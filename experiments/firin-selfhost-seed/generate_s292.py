"""S292 independent bounded unroll/tail plans, exact V110 kernel semantics."""
FAMILIES=("chain3","chain6","chain12","register","parallel23","parallel29","parallel33","parallel39","lea7","lea11","super45","super81")
WIDTHS=(3,5,6,7,8,12,16)
MODES=("loop","binary","nested")
PLAN=tuple(f"{f}-g{i}" for f in FAMILIES for i in range(21))
FIB=[0,1]
for _ in range(17):FIB.append(FIB[-1]+FIB[-2])

def geometry(lane):
 family,g=lane.rsplit("-g",1);g=int(g)
 assert family in FAMILIES and 0<=g<21
 return family,WIDTHS[g//3],MODES[g%3]
def linear(a,b):
 terms=[]
 for k,v in ((a,"a"),(b,"b")):
  if k:terms.append(v if k==1 else f"{k}*{v}")
 return "("+"+".join(terms)+")" if len(terms)>1 else terms[0] if terms else "0"
def candidate(lane):
 family,w,mode=geometry(lane)
 if family.startswith("chain"):
  n=int(family[5:])
  header=["let n=input64","let t=input64"]+[f"let {v}=input64" for v in "abcdef"]+["let left=n"]
  expr="t"
  for j in range(n):expr=f"({expr}{'+^*-+^'[j%6]}{'abcdef'[j%6]})"
  def block(k):return [f"set t={expr}"]*k+[f"set left=left-{k}"]
 elif family=="register":
  header=["let n=input64","let a=input64","let b=input64","let t=0","let left=n","let x=0"]
  def block(k):
   result=[]
   for j in range(k):
    av=linear(FIB[j+1],FIB[j]);bv="b" if j==0 else linear(FIB[j],FIB[j-1])
    result.append(f"set t=(t+{av})^{bv}")
   result += [f"set x={linear(FIB[k+1],FIB[k])}",f"set b={linear(FIB[k],FIB[k-1])}","set a=x",f"set left=left-{k}"]
   return result
 else:
  m=int(family[8:] if family.startswith("parallel") else family[5:] if family.startswith("super") else family[3:])
  header=["let n=input64","let a=input64","let i=0","let t=7","let left=n"]
  def block(k):
   return [f"set t=((t^a)*{m})+"+("i" if j==0 else f"(i+{j})") for j in range(k)]+[f"set i=i+{k}",f"set left=left-{k}"]
 lines=header+[f"while {w-1}<left"]+block(w)+["end"]
 if mode=="loop":lines+=["while 0<left"]+block(1)+["end"]
 elif mode=="binary":
  for k in (8,4,2,1):
   if k<w:lines += [f"if {k-1}<left"]+block(k)+["end"]
 else:
  for _ in range(w-1):lines+=["if 0<left"]+block(1)
  lines+=["end"]*(w-1)
 return ("\n".join(lines+["write64 t","exit 0"])+"\n").encode()
