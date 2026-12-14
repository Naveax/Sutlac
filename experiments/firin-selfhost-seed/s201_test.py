from pathlib import Path
import ctypes,random,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));fs=[]
for name in ('base','split','near_run'):
 f=getattr(L,name);f.argtypes=[U,U,U];f.restype=U;fs.append(f)
L.near_try.argtypes=[U,U,U,ctypes.POINTER(U)];L.near_try.restype=ctypes.c_int
L.measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),U,ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];L.measure.restype=U
def floor(n,m,a,b):
 s=0
 while True:
  q,a=divmod(a,m);s+=n*(n-1)//2*q
  q,b=divmod(b,m);s+=n*q
  y=a*n+b
  if y<m:return s
  n,b=divmod(y,m);m,a=a,m
def oracle(n,x,a):return sum((floor(n,1<<k,a,x)&1)<<k for k in range(64))
r=random.Random(201);rows=set();counts=[0,0,0]
for k in (16,17,24,32,40,48,62,63):
 h=1<<k
 for b in (1,2,3,7,22,255,256,1023,65535,65536):
  for a in (h+b,h-b):
   bound=(h-1)//b+1
   for n in (0,1,2,3,bound-1,bound,bound+1,M):
    for x in (0,h-1,r.getrandbits(64)):
     rows.add((n,x,a&M));rows.add((n,x,-a&M))
# Independent full-width random fallback cases.
for _ in range(4096):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
for n,x,a in sorted(rows):
 want=oracle(n,x,a);z=U();kind=L.near_try(n,x,a,ctypes.byref(z));assert 0<=kind<=2;counts[kind]+=1
 if kind:assert z.value==want,(n,x,a,kind,z.value,want)
 for f in fs:assert f(n,x,a)==want,(f.__name__,n,x,a)
print('S201_ACCEPT',json.dumps(dict(rows=len(rows),oracle=3*len(rows),admitted=counts[1]+counts[2],paths=counts)),flush=True)
strides=(0,1,22,0x9e3779b97f4a7c15,0x4000000000000001,0x4000000000000016,0x3fffffffffffffea,0x1000000ff,0x3fffffffffff0001,0x123456789abcdef)
for n in (127,256,1024,20000,32749,1048576,16777216):
 for a in strides:
  xs=[r.getrandbits(64) for _ in range(64)];arr=(U*len(xs))(*xs);want=sum(oracle(n,x,a) for x in xs)&M;raw=[[],[],[]];reps=8
  for j in range(11):
   order=[0,1,2];r.shuffle(order)
   for k in order:
    z=U();dt=L.measure(k,n,arr,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
    if j>=4:raw[k].append(dt/(len(xs)*reps))
  print('S201_RAW',json.dumps(dict(n=n,a=hex(a),ns=raw)),flush=True)
