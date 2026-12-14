from pathlib import Path
import ctypes,random,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));L.initialize();fs=[];abi=[]
for name in ('ref','tab44','skip44','compact34','skip34','swar44','guard44'):
 f=getattr(L,name);f.argtypes=[U,U,U];f.restype=U;fs.append(f)
 if name!='ref':
  g=getattr(L,'abi_'+name);g.argtypes=[U,U,U];g.restype=ctypes.c_int;abi.append(g)
L.measure.argtypes=[ctypes.c_uint,U,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];L.measure.restype=U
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
# Independent proof including otherwise unreachable padded top digit maps.
import struct
map_checks=0
for w,groups,digits,name in ((4,16,range(16),'map44.bin'),(3,22,range(1,8),'map34c.bin')):
 data=Path(name).read_bytes();vals=struct.unpack('<'+'Q'*(len(data)//8),data);idx=0
 for rev in (False,True):
  for k in range(groups):
   for digit in digits:
    n=(digit<<(w*k))%M;n=M-n if rev else n
    for pos in range(16):
     columns=[oracle(n,1<<(pos*4+j)) for j in range(4)]
     for v in range(16):
      want=apply(columns,v);assert vals[idx]==want,(w,rev,k,digit,pos,v);idx+=1;map_checks+=1
 assert idx==len(vals)
r=random.Random(203);ds=(0,1,2,8,16,17,31,32,33,255,256,257,1024,32749,1<<20,2**32-1,2**32,2**32+1,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x5555555555555555,M-3,M-2,M-1,M)
rows={(n,i,x) for n in ds for i in (0,1,n,M) for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])};rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(4096));rows.update((r.getrandbits(64),0,r.getrandbits(64)) for _ in range(4096));rows.update((n,0,r.getrandbits(64)) for k in range(64) for n in (1<<k,M-(1<<k)))
for n,i,x in sorted(rows):
 want=oracle(max(0,n-i),x)
 for f in fs:assert f(n,i,x)==want,(n,i,x,f.__name__,want,f(n,i,x))
 for g in abi:assert g(n,i,x)==1,(n,i,x,g.__name__)
print('S203_ACCEPT',json.dumps(dict(rows=len(rows),map_checks=map_checks,oracle=len(rows)*len(fs),abi=len(rows)*len(abi))),flush=True)
for n in ds:
 xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=32;raw=[[] for _ in fs]
 for j in range(11):
  order=list(range(len(fs)));r.shuffle(order)
  for k in order:
   z=U();elapsed=L.measure(k,n,0,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(elapsed/(len(xs)*reps))
 print('S203_RAW',json.dumps(dict(n=str(n),ns=raw)),flush=True)
