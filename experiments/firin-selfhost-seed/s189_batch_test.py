from pathlib import Path
import ctypes,random,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()))
for name in ('initialize','poly_init','maps_init'):getattr(L,name).restype=U;getattr(L,name)()
L.batch189_run.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.POINTER(U),ctypes.c_size_t];L.batch189_run.restype=None
L.batch189_measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint];L.batch189_measure.restype=U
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
r=random.Random(189);ns=(0,1,8,9,32,255,256,257,32749,1<<40,M-2,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
sizes=(0,1,2,3,4,16,64,511,512,1024,2048);checks=0
for n in ns+tuple(r.getrandbits(64) for _ in range(12)):
 for size in sizes:
  xs=[r.getrandbits(64) for _ in range(size)];want=[oracle(n,x) for x in xs];src=(U*size)(*xs)
  for k in range(7):
   dest=(U*(size+2))();dest[0]=0x123456789;dest[size+1]=0x987654321
   L.batch189_run(k,n,src,ctypes.cast(ctypes.byref(dest,8),ctypes.POINTER(U)),size)
   assert list(dest)[1:-1]==want and dest[0]==0x123456789 and dest[size+1]==0x987654321,(n,size,k)
   same=(U*size)(*xs);L.batch189_run(k,n,same,same,size);assert list(same)==want,(n,size,k,'inplace')
   checks+=2*size+2
print('S189_ACCEPT',json.dumps(dict(checks=checks,hw=bool(L.poly_supported()),cases=27*len(sizes)*7)),flush=True)
for n in (0,1,8,32,255,256,32749,1<<40,M-1,0xaaaaaaaaaaaaaaaa,0x123456789abcdef):
 for size in (1,4,16,64,256,512,1024,4096):
  xs=[r.getrandbits(64) for _ in range(size)];want=[oracle(n,x) for x in xs];src=(U*size)(*xs);out=(U*size)();reps=max(1,min(128,4096//size));raw=[[] for _ in range(7)]
  for j in range(9):
   order=list(range(7));r.shuffle(order)
   for k in order:
    dt=L.batch189_measure(k,n,src,out,size,reps);assert list(out)==want,(n,size,k)
    if j>=2:raw[k].append(dt/(size*reps))
  print('S189_RAW',json.dumps(dict(n=str(n),size=size,ns=raw)),flush=True)
