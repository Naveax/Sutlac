from pathlib import Path
import ctypes,random,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));L.initialize.restype=U;L.initialize()
fs=[]
for name in ('combo_run','hybrid4','hybrid8','hybrid16','hybrid32'):
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U;fs.append(f)
L.hybrid_measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];L.hybrid_measure.restype=U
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
 for k in range(64):
  if n>>k&1:x=apply(mat[k],x)
 return x
r=random.Random(185);ns=tuple(range(0,65))+tuple(M-i for i in range(1,65))+(127,128,255,256,257,1024,32749,1<<20,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x123456789abcdef,M)
rows={(n,x) for n in ns for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])};rows.update((r.getrandbits(64),r.getrandbits(64)) for _ in range(4096))
for n,x in sorted(rows):
 want=oracle(n,x)
 for f in fs:assert f(n,x)==want,(n,x,f.__name__)
print('S185_ACCEPT',json.dumps(dict(rows=len(rows),oracle=len(rows)*len(fs))),flush=True)
for n in ns:
 xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=32;raw=[[] for _ in fs]
 for j in range(11):
  order=list(range(len(fs)));r.shuffle(order)
  for k in order:
   z=U();elapsed=L.hybrid_measure(k,n,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(elapsed/(len(xs)*reps))
 print('S185_RAW',json.dumps(dict(n=n,ns=raw)),flush=True)
