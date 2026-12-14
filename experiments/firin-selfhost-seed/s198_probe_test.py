import ctypes,random,sys,json,statistics
from pathlib import Path
U=ctypes.c_uint64; M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));fs=[]
for name in ('base','split','leaf','filter','fast','unit'):
 f=getattr(L,name);f.argtypes=[U,U,U];f.restype=U;fs.append(f)
abi=[]
for name in ('abi_base','abi_split','abi_leaf','abi_filter','abi_fast','abi_unit'):
 f=getattr(L,name);f.argtypes=[U,U,U];f.restype=ctypes.c_int;abi.append(f)
L.split_try.argtypes=[U,U,U,ctypes.POINTER(U)];L.split_try.restype=ctypes.c_int
L.split_measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),U,ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];L.split_measure.restype=U
def floor(n,m,a,b):
 s=0
 while True:
  q,a=divmod(a,m);s+=n*(n-1)//2*q
  q,b=divmod(b,m);s+=n*q
  y=a*n+b
  if y<m:return s
  n,b=divmod(y,m);m,a=a,m
def oracle(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
r=random.Random(194);rows=set();counts=[0,0,0]
for k in range(2,64):
 for j in sorted({0,k//2,k-1}):
  for a in ((1<<k)+(1<<j),(1<<k)-(1<<j)):
   for n in (2,3,((1<<k)>>j)-1,((1<<k)>>j),((1<<k)>>j)+1):
    if n<=M:
     for x in (0,(1<<k)-1,r.getrandbits(64)):
      rows.add((n,x,a&M));rows.add((n,x,-a&M))
rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(2048))
for n in (0,1,2,3,256,32749,M):
 for a in (0,1,M,1<<63,0x4000000000000001,0x3fffffffffffffff):
  for x in (0,1,M):rows.add((n,x,a))
for n,x,a in sorted(rows):
 want=oracle(n,x,a);z=U();kind=L.split_try(n,x,a,ctypes.byref(z));assert 0<=kind<=2;counts[kind]+=1
 if kind:assert z.value==want,(n,x,a,kind,z.value,want)
 for f,g in zip(fs,abi):
  assert f(n,x,a)==want,(n,x,a,f.__name__)
  assert g(n,x,a)==1,(n,x,a,g.__name__)
print('S198_ACCEPT',json.dumps(dict(rows=len(rows),native_oracle=6*len(rows),native_abi=6*len(rows),c_prototype=counts[1]+counts[2],checks=12*len(rows)+counts[1]+counts[2],paths=counts)),flush=True)
strides=(0,1,M,1<<32,(-(1<<32))&M,22,0x9e3779b97f4a7c15,0x4000000000000001,0x3fffffffffffffff,0x100000001,0xffffffff,0x8000000000000001,0x123456789abcdef)
for n in (127,256,1024,20000,32749,1048576,16777216):
 for a in strides:
  xs=[r.getrandbits(64) for _ in range(64)];arr=(U*len(xs))(*xs);want=sum(oracle(n,x,a) for x in xs)&M;raw=[[] for _ in fs];reps=8
  for j in range(11):
   order=list(range(len(fs)));r.shuffle(order)
   for k in order:
    z=U();elapsed=L.split_measure(k,n,arr,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
    if j>=4:raw[k].append(elapsed/(len(xs)*reps))
  print('S198_RAW',json.dumps(dict(n=n,a=hex(a),ns=raw)),flush=True)
