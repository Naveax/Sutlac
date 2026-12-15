"""S291 deterministic pure-STC odd-power algorithms; Python only generates source/test data."""
PAIRS=(("affine_multi","nested"),("affine_multi","hybrid"),("cfg_backedge","nested"),("hash1","nested"),("hash1","hybrid"))
BASE={"affine_multi":5,"cfg_backedge":19**8,"hash1":1099511628211}
PERIOD_BITS={"affine_multi":62,"cfg_backedge":59,"hash1":62}
MOD=1<<64
PLAN=tuple(f"{f}-{m}-g{g}" for f,m in PAIRS for g in range(50))
def geometry(lane):
 kind,g=lane.rsplit("-g",1);family,mode=kind.rsplit("-",1);g=int(g)
 assert (family,mode) in PAIRS and 0<=g<50
 w=5+g//10;second=2+(g//2)%5;tail=3+g%2
 widths=[w,second];bits=PERIOD_BITS[family]
 while sum(widths)<bits:widths.append(tail)
 return family,mode,g,widths,bits
def candidate(lane):
 name,mode,g,widths,bits=geometry(lane);base=BASE[name]
 assert pow(base,1<<bits,MOD)==1 and pow(base,1<<(bits-1),MOD)!=1
 shifts=[sum(widths[:j]) for j in range(len(widths))]
 offsets=[sum(1<<w for w in widths[:j]) for j in range(len(widths))]
 table=[pow(base,d<<s,MOD) for w,s in zip(widths,shifts) for d in range(1<<w)]
 assert len(table)<=2000
 lines=[f"array coef[{len(table)}]"]
 if name=="hash1":lines+=["array guard[1]"]
 lines+=["let n=input64"]
 if name=="hash1":lines+=["let k=input64","let v=input64","let t=7"]
 elif name=="cfg_backedge":lines+=["let a=input64","let t=7"]
 else:lines+=["let t=input64"]
 if mode=="nested":lines+=["let u=1"]
 else:lines+=["let pos=0"]
 lines += [f"set coef[{i}]={v}" for i,v in enumerate(table)]
 body=[]
 if mode=="nested":
  # Two independent accumulators. Complete windows above the period are identities.
  body.append(f"set t=t*coef[n%{1<<widths[0]}]")
  for j in range(1,len(widths)):
   s=shifts[j];dest="u" if j%2 else "t"
   body += [f"if {(1<<s)-1}<n",f"set {dest}={dest}*coef[{offsets[j]}+shr64(n,{s})%{1<<widths[j]}]"]
  body += ["end"]*(len(widths)-1)+["set t=t*u"]
 else:
  # Reduce exponent to the exact order only for the dynamic tail. No division by a wide constant.
  w,second,tail=widths[:3];cut=64-bits
  body += [f"set n=shl64(n,{cut})",f"set n=shr64(n,{cut})",
   f"set t=t*coef[n%{1<<w}]",f"set n=shr64(n,{w})","if 0<n",
   f"set t=t*coef[{offsets[1]}+n%{1<<second}]",f"set n=shr64(n,{second})",
   f"set pos={offsets[2]}","while 0<n",f"set t=t*coef[pos+n%{1<<tail}]",
   f"set n=shr64(n,{tail})",f"set pos=pos+{1<<tail}","end","end"]
 if name=="hash1":
  lines += ["if 15<k","set guard[k]=v","end","if v%9223372036854775808==0","set t=t^((n%2)*v)"]+body+["else","while 7<n"]
  lines += ["set t=(t^v)*1099511628211"]*8+["set n=n-8","end","while 0<n","set t=(t^v)*1099511628211","set n=n-1","end","end"]
 elif name=="cfg_backedge":lines += ["if 0<n","set t=(7+a)*893871739","set n=n-1"]+body+["end"]
 else:lines += body
 lines += ["write64 t","exit 0"]
 return ("\n".join(lines)+"\n").encode(),table,widths,bits

def mathematical_preflight():
 import random,hashlib
 rng=random.Random(291000);seen=set();count=0
 for lane in PLAN:
  name,mode,g,widths,bits=geometry(lane);src,table,actual,period=candidate(lane)
  assert widths==actual and bits==period
  digest=hashlib.sha256(src).hexdigest();assert digest not in seen;seen.add(digest)
  for n in [0,1,(1<<bits)-1,1<<bits,(1<<bits)+1,(1<<64)-1]+[rng.getrandbits(64) for _ in range(32)]:
   shift=offset=0;x=y=1
   for j,w in enumerate(widths):
    digit=(n>>shift)&((1<<w)-1)
    if j%2:x=x*table[offset+digit]%MOD
    else:y=y*table[offset+digit]%MOD
    shift+=w;offset+=1<<w
   assert x*y%MOD==pow(BASE[name],n,MOD)
   count+=1
 assert len(seen)==250
 return count
