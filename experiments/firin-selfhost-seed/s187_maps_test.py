from pathlib import Path
import ctypes,random,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()))
for n in ('initialize','poly_init','maps_init','maps_bytes'):getattr(L,n).restype=U
L.initialize();L.poly_init();init=L.maps_init();hw=bool(L.poly_supported())
fs=[]
for name in ('combo_run','poly_hw','map4_run','map8_run','map88_run','map88_guarded'):
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U;fs.append(f)
for n in ('measure','maps_measure'):
 f=getattr(L,n);f.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];f.restype=U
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
r=random.Random(187);ns=(0,1,8,9,16,32,33,64,127,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])};rows.update((r.getrandbits(64),r.getrandbits(64)) for _ in range(4096))
for n,x in sorted(rows):
 want=oracle(n,x)
 for f in fs:assert f(n,x)==want,(n,x,f.__name__)
print('S187_ACCEPT',json.dumps(dict(rows=len(rows),oracle=len(rows)*len(fs),hw=hw,bytes=L.maps_bytes(),init_ns=init)),flush=True)
for n in ns:
 xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=32;raw=[[] for _ in fs]
 for j in range(11):
  order=list(range(len(fs)));r.shuffle(order)
  for k in order:
   z=U();f=L.measure if k==0 else L.maps_measure;mode=3 if k==0 else k-1;elapsed=f(mode,n,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(elapsed/(len(xs)*reps))
 print('S187_RAW',json.dumps(dict(n=n,ns=raw)),flush=True)
