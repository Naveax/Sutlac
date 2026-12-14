import ctypes,random,sys,json
from pathlib import Path
U=ctypes.c_uint64;M=(1<<64)-1;P=0x13ed4a358913201
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));hw=bool(L.initialize());fs=[]
for name in ('sequential','fused_scalar','fused3','fused4','fused4u'):
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U;fs.append(f)
L.multiply.argtypes=[U,U];L.multiply.restype=U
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
def mul(a,b):
 z=0
 while b:
  v=b&-b;z^=a<<(v.bit_length()-1);b^=v
 while z.bit_length()>64:z^=((1<<64)|P)<<(z.bit_length()-65)
 return z
r=random.Random(209);pairs=[(r.getrandbits(64),r.getrandbits(64)) for _ in range(8192)]
for a,b in pairs:assert L.multiply(a,b)==mul(a,b)
ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
rows=[(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])]+[(r.getrandbits(64),r.getrandbits(64)) for _ in range(2048)]
for n,x in rows:
 want=oracle(n,x)
 for f in fs:assert f(n,x)==want,(n,x,f.__name__)
print('S209_ACCEPT',json.dumps(dict(hw=hw,rows=len(rows),oracle=len(rows)*len(fs),mul=len(pairs))),flush=True)
for n in ns:
 xs=[r.getrandbits(64) for _ in range(128)];arr=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=16;raw=[[] for _ in fs]
 for j in range(11):
  order=list(range(len(fs)));r.shuffle(order)
  for k in order:
   z=U();dt=L.measure(k,n,arr,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(dt/(len(xs)*reps))
 print('S209_RAW',json.dumps(dict(n=str(n),ns=raw)),flush=True)
L.disable_vector.restype=None;L.disable_vector()
for a,b in pairs:assert L.multiply(a,b)==mul(a,b)
for n,x in rows:
 want=oracle(n,x)
 for f in fs[2:]:assert f(n,x)==want
print('S209_FALLBACK',json.dumps(dict(checks=len(pairs)+len(rows)*3)),flush=True)
