"""S297 rotating two-state recurrence, exact V110 register workload."""
FAMILIES=("register",)
WIDTHS=tuple(range(2,25,2))
MODES=("paired_loop","paired_binary")
PLAN=tuple(f"register-g{i}" for i in range(24))
def geometry(lane):
 f,g=lane.rsplit("-g",1);g=int(g)
 assert f=="register" and 0<=g<24
 return f,WIDTHS[g//2],MODES[g%2]
def candidate(lane):
 f,w,mode=geometry(lane)
 def block(k):
  assert k%2==0
  return ["set t=(t+a)^b","set b=a+b","set t=(t+b)^a","set a=a+b"]*(k//2)+[f"set left=left-{k}"]
 lines=["let n=input64","let a=input64","let b=input64","let t=0","let left=n",f"while {w-1}<left"]+block(w)+["end"]
 if mode=="paired_loop":lines+=["while 1<left"]+block(2)+["end"]
 else:
  for k in (16,8,4,2):
   if k<w:lines += [f"if {k-1}<left"]+block(k)+["end"]
 lines += ["if 0<left","set t=(t+a)^b","end","write64 t","exit 0"]
 return ("\n".join(lines)+"\n").encode()
