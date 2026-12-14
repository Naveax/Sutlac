from pathlib import Path
import ctypes,random,json,sys
from s199_gen import tables
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()));L.initialize();fs=[];abi=[]
for name in ('ref','w2','w4','w4u4','w4branch','tab24','tab44','tab28'):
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
basis=[[1<<k for k in range(64)]]
for _ in range(63):basis.append([step(x) for x in basis[-1]])
coeff_checks=0
for w in (2,4):
 t=tables(w);idx=0
 for rev in (False,True):
  for k in range(64//w):
   for j in range(1<<w):
    n=j<<(w*k);n=M-n if rev else n;p=t[idx];idx+=1
    for bit in range(64):
     z=0;q=p
     while q:
      v=q&-q;z^=basis[v.bit_length()-1][bit];q^=v
     assert z==oracle(n,1<<bit),(w,rev,k,j,bit);coeff_checks+=1
# Check each embedded table entry against an independently squared forward matrix.
import struct
map_checks=0
for w,b in ((2,4),(4,4),(2,8)):
 data=Path(f'map{w}{b}.bin').read_bytes();vals=struct.unpack('<'+'Q'*(len(data)//8),data);idx=0
 for rev in (False,True):
  for k in range(64//w):
   for digit in range(1<<w):
    n=digit<<(w*k);n=M-n if rev else n
    for pos in range(64//b):
     columns=[oracle(n,1<<(pos*b+j)) for j in range(b)]
     for v in range(1<<b):
      want=apply(columns,v);assert vals[idx]==want,(w,b,rev,k,digit,pos,v);idx+=1;map_checks+=1
 assert idx==len(vals)
r=random.Random(200);ds=(0,1,2,8,16,17,31,32,33,255,256,257,1024,32749,1<<20,2**32-1,2**32,2**32+1,1<<40,1<<63,0xaaaaaaaaaaaaaaaa,0x5555555555555555,M-3,M-2,M-1,M)
rows={(n,i,x) for n in ds for i in (0,1,n,M) for x in (0,1,M,*[r.getrandbits(64) for _ in range(8)])};rows.update(tuple(r.getrandbits(64) for _ in range(3)) for _ in range(4096));rows.update((r.getrandbits(64),0,r.getrandbits(64)) for _ in range(4096))
for n,i,x in sorted(rows):
 want=oracle(max(0,n-i),x)
 for f in fs:assert f(n,i,x)==want,(n,i,x,f.__name__,want,f(n,i,x))
 for g in abi:assert g(n,i,x)==1,(n,i,x,g.__name__)
print('S200_ACCEPT',json.dumps(dict(rows=len(rows),coeff_checks=coeff_checks,map_checks=map_checks,oracle=len(rows)*len(fs),abi=len(rows)*len(abi))),flush=True)
for n in ds:
 xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=32;raw=[[] for _ in fs]
 for j in range(11):
  order=list(range(len(fs)));r.shuffle(order)
  for k in order:
   z=U();elapsed=L.measure(k,n,0,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(elapsed/(len(xs)*reps))
 print('S200_RAW',json.dumps(dict(n=str(n),ns=raw)),flush=True)
