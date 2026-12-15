"""S293: explicit source-level loop geometry, never input-specific results."""
PACKS=[["lea13","lea17","lea19","lea21","lea37"],["lea41","lea73","parallel43","parallel49","parallel75"],["parallel77","dep1","odd0","odd1","odd2"],["odd3","odd4","odd5","dep2","dep4"],["dep8","dep6","dep10","dep12","dep16"],["dep24","dep256","dep65536","dep4294967296","dep18446744073709551614"],["parallel14","parallel22","parallel26","parallel38","parallel42"],["parallel74","hash0","hash3","hash6","hash7"],["reuse2","reuse4","reuse8","scheduled","scheduled_zero"],["mod_const_3","mod_const_5","mod_const_6","mod_const_7","mod_const_9"],["mod_const_10","mod_const_257","mod_const_65537","mod_runtime_small","mod_runtime_wide"],["invariant","repeated","constant","constant_call","mod_runtime_mask"]]
WIDTHS=tuple(range(5,15))
MODES=("remaining","binary","nested","remainder_first","aligned_end")
M=(1<<64)-1
def config(package,index):
 assert 0<=package<12 and 0<=index<250
 f=PACKS[package][index//50];g=index%50
 return f,WIDTHS[g//5],MODES[g%5]
def spec(f):
 h=["let n=input64"];pre=[];body=[];post=[];counter="i"
 if f.startswith(("lea","parallel","dep","odd")):
  m=int(f[8:] if f.startswith("parallel") else (1,3,7,45,81,45)[int(f[3:])] if f.startswith("odd") else f[3:])
  h+=["let a=input64","let t=7","let i=0"]
  if m%2==0:
   cap=(64+(m&-m).bit_length()-2)//((m&-m).bit_length()-1)
   pre += [f"if {cap}<n",f"set i=n-{cap}","set t=0","end"]
  body=[f"set t=(t^a)*{m}+i","set i=i+1"]
 elif f.startswith("hash"):
  m=(1099511628211,1099511628211,1099511628211,45,45,1,6,24,0)[int(f[4:])]
  h=["array guard[16]"]+h+["let k=input64","let v=input64","let t=7","let i=0"]
  pre=["set guard[k]=v"]
  if m%2==0:
   cap=(64+(m&-m).bit_length()-2)//((m&-m).bit_length()-1)
   pre += [f"if {cap}<n",f"set i=n-{cap}","set t=0","end"]
  body=[f"set t=(t^v)*{m}","set i=i+1"]
 elif f.startswith("reuse"):
  h=["array guard[4096]"]+h+["let k=input64","let v=input64","let t=7","let i=0"]
  pre=["set guard[k]=v"];expr="t"
  for j in range(int(f[5:])):expr=f"({expr}{'+^*-'[j%4]}v)"
  body=[f"set t={expr}","set i=i+1"]
 elif f.startswith("scheduled"):
  h+=["let a=input64","let b=input64","let c=input64","let d=input64","let i=0","let t=0","let value=a*b+c*d","let stride=b+d"]
  body=["set t=t^value","set value=value+stride","set i=i+1"]
 elif f.startswith("mod_"):
  h+=["let a=input64"]
  if f.startswith("mod_runtime"):h+=["let m=input64"];m="m"
  else:m=f.rsplit("_",1)[1]
  h+=["let i=0","let t=7"];body=[f"set t=((t^a)+i)%{m}","set i=i+1"]
 elif f in ("invariant","repeated"):
  h+=["let a=input64","let b=input64","let k=a*b","let i=0","let t=0"]
  body=(["set t=(t^k)*3+i"] if f=="invariant" else ["set t=k+(k^t)","set k=k+b"])+["set i=i+1"]
 elif f in ("constant","constant_call"):
  h+=["let i=0","let t=0"];k=11352 if f=="constant" else 965
  body=[f"set t=(t^{k})*3+i","set i=i+1"]
 else:raise ValueError(f)
 return h,pre,body,post
def baseline(f):
 h,pre,body,post=spec(f)
 return ("\n".join(h+pre+["while i<n"]+body+["end"]+post+["write64 t","exit 0"])+"\n").encode()
def candidate(package,index):
 f,w,mode=config(package,index);h,pre,body,post=spec(f)
 block=lambda k:body*k
 if mode=="aligned_end":h+=["let stop=0"]
 s=h+pre
 if mode=="remainder_first":
  s+= [f"while 0<((n-i)%{w})"]+body+["end","while i<n"]+block(w)+["end"]
 elif mode=="aligned_end":
  s += [f"set stop=n-((n-i)%{w})","while i<stop"]+block(w)+["end","while i<n"]+body+["end"]
 else:
  s += [f"while {w-1}<(n-i)"]+block(w)+["end"]
  if mode=="remaining":s+=["while i<n"]+body+["end"]
  elif mode=="binary":
   for k in (8,4,2,1):
    if k<w:s += [f"if {k-1}<(n-i)"]+block(k)+["end"]
  else:
   for _ in range(w-1):s+=["if i<n"]+body
   s+=["end"]*(w-1)
 return ("\n".join(s+post+["write64 t","exit 0"])+"\n").encode()
def oracle(f,words):
 n=words[0]
 if f.startswith(("lea","parallel","dep","odd")):
  m=int(f[8:] if f.startswith("parallel") else (1,3,7,45,81,45)[int(f[3:])] if f.startswith("odd") else f[3:]);a=words[1];t=7
  for i in range(n):t=((t^a)*m+i)&M
  return t
 if f.startswith("hash"):
  m=(1099511628211,1099511628211,1099511628211,45,45,1,6,24,0)[int(f[4:])];k,v=words[1:];assert k<16;t=7
  for i in range(n):t=((t^v)*m)&M
  return t
 if f.startswith("reuse"):
  k,v=words[1:];assert k<4096;t=7
  for i in range(n):
   for j in range(int(f[5:])):t=((t+v) if j%4==0 else (t^v) if j%4==1 else (t*v) if j%4==2 else (t-v))&M
  return t
 if f.startswith("scheduled"):
  a,b,c,d=words[1:];t=0
  for i in range(n):t^=((a+i)*b+(c+i)*d)&M
  return t
 if f.startswith("mod_"):
  a=words[1];m=words[2] if f.startswith("mod_runtime") else int(f.rsplit("_",1)[1]);t=7
  for i in range(n):t=(((t^a)+i)&M)%m
  return t
 t=0
 if f=="repeated":
  a,b=words[1:]
  for i in range(n):
   k=((a+i)*b)&M;t=(k+(k^t))&M
  return t
 k=words[1]*words[2]&M if f=="invariant" else 11352 if f=="constant" else 965
 for i in range(n):t=((t^k)*3+i)&M
 return t
