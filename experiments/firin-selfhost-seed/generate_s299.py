"""S299: bounded even-multiplier recurrence with one index update per block."""
from generate_s293 import baseline,oracle,M
FAMILIES=("parallel14","parallel22","parallel26","parallel38","parallel42","parallel74","dep2","dep4","dep6","dep8","dep16","dep24")
WIDTHS=(2,3,4,6,8,12)
MODES=("remaining","hoisted_stop")
PACKS=(FAMILIES[:6],FAMILIES[6:])
def multiplier(f):
 return int(f[8:] if f.startswith("parallel") else f[3:])
def cap(f):
 m=multiplier(f);v=(m&-m).bit_length()-1
 assert v>0
 return (64+v-1)//v
def config(p,index):
 assert 0<=p<2 and 0<=index<72
 return PACKS[p][index//12],WIDTHS[index%12//2],MODES[index%2]
def candidate(p,index):
 f,w,mode=config(p,index);m=multiplier(f);c=cap(f)
 lines=["let n=input64","let a=input64","let t=7","let i=0"]
 if mode=="hoisted_stop":lines+=["let stop=0"]
 lines += [f"if {c}<n",f"set i=n-{c}","end"]
 def block(k):
  return [f"set t=(t^a)*{m}+"+("i" if j==0 else f"(i+{j})") for j in range(k)]+[f"set i=i+{k}"]
 if mode=="hoisted_stop":
  lines += [f"if {w-1}<n",f"set stop=n-{w-1}","end","while i<stop"]
 else:lines += [f"while {w-1}<(n-i)"]
 lines += block(w)+["end","while i<n"]+block(1)+["end","write64 t","exit 0"]
 return ("\n".join(lines)+"\n").encode()
def bounded_oracle(f,n,a):
 # Independent suffix oracle: retain five extra recurrence steps and an arbitrary
 # seed. Each even multiplication cancels at least v2(m) low-bit differences.
 c=cap(f);m=multiplier(f);start=max(0,n-c-5)
 def apply(t):
  for i in range(start,n):t=((t^a)*m+i)&M
  return t
 expected=apply(7)
 if start:
  assert expected==apply(M)==apply(0)==apply(1<<63)
 return expected
