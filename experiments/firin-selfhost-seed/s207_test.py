import ctypes,random,sys,statistics,json
from pathlib import Path
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));hw=L.initialize();fs=[];ms=[]
for name in ('scalar','vector'):
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U;fs.append(f)
for name in ('map_scalar','map_vector'):
 f=getattr(L,name);f.argtypes=[ctypes.c_uint,ctypes.c_uint,U];f.restype=U;ms.append(f)
L.measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];L.measure.restype=U
def step(x):
 x^=(x<<13)&M;x^=x>>7;x^=(x<<17)&M;return x
def apply(m,x):
 z=0
 while x:
  v=x&-x;z^=m[v.bit_length()-1];x^=v
 return z
mat=[[step(1<<k) for k in range(64)]]
for _ in range(63):mat.append([apply(mat[-1],x) for x in mat[-1]])
def oracle(n,x):
 while n:
  v=n&-n;x=apply(mat[v.bit_length()-1],x);n^=v
 return x
r=random.Random(207);checks=0
for d in (0,1):
 for k in range(64):
  n=M-(1<<k) if d else 1<<k
  for x in (0,M,*[1<<i for i in range(64)],*[r.getrandbits(64) for _ in range(4)]):
   want=oracle(n,x)
   for f in ms:assert f(d,k,x)==want,(d,k,x,f.__name__);checks+=1
ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
rows=[(n,x) for n in ns for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])]+[(r.getrandbits(64),r.getrandbits(64)) for _ in range(2048)]
for n,x in rows:
 want=oracle(n,x)
 for f in fs:assert f(n,x)==want,(n,x,f.__name__);checks+=1
print('S207_ACCEPT',json.dumps(dict(hw=bool(hw),checks=checks,rows=len(rows))),flush=True)
for n in ns:
 xs=[r.getrandbits(64) for _ in range(128)];arr=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=32;raw=[[],[]]
 for j in range(11):
  order=[0,1];r.shuffle(order)
  for k in order:
   z=U();dt=L.measure(k,n,arr,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(dt/(len(xs)*reps))
 print('S207_RAW',json.dumps(dict(n=str(n),ns=raw)),flush=True)
L.disable_vector.restype=None;L.disable_vector()
fallback=0
for n,x in rows:
 assert fs[1](n,x)==oracle(n,x);fallback+=1
for d in (0,1):
 for k in range(64):
  for x in (0,M,1<<k,r.getrandbits(64)):
   assert ms[1](d,k,x)==oracle(M-(1<<k) if d else 1<<k,x);fallback+=1
print('S207_FALLBACK',json.dumps(dict(checks=fallback)),flush=True)
