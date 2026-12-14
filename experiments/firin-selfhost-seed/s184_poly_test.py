from pathlib import Path
import ctypes,random,statistics,json,sys
U=ctypes.c_uint64;M=(1<<64)-1
L=ctypes.CDLL(str(Path(sys.argv[1]).resolve()))
for name in ('initialize','poly_init','poly_mod','poly_mu','poly_bytes'):getattr(L,name).restype=U
init=L.initialize();pi=L.poly_init();hw=bool(L.poly_supported());p=L.poly_mod();mu=L.poly_mu()
F=[]
for name in ('basis_run','combo_run','poly_scalar','poly_hw')[:4 if hw else 3]:
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U;F.append(f)
for name in ('poly_mul','poly_mul_hw'):
 f=getattr(L,name);f.argtypes=[U,U];f.restype=U
for name in ('measure','poly_measure'):
 f=getattr(L,name);f.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];f.restype=U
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
def pmul(a,b):
 z=0
 while b:
  v=b&-b;z^=a<<(v.bit_length()-1);b^=v
 mod=(1<<64)|p
 while z.bit_length()>64:z^=mod<<(z.bit_length()-65)
 return z
r=random.Random(184);checks=0
for i in range(16384):
 a=r.getrandbits(64);b=r.getrandbits(64);want=pmul(a,b)
 assert L.poly_mul(a,b)==want;checks+=1
 if hw:assert L.poly_mul_hw(a,b)==want;checks+=1
ns=(0,1,8,32,33,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])};rows.update((r.getrandbits(64),r.getrandbits(64)) for _ in range(4096))
for n,x in sorted(rows):
 want=oracle(n,x)
 for f in F:assert f(n,x)==want,(n,x,f.__name__,want,f(n,x))
print('S184_ACCEPT',json.dumps(dict(rows=len(rows),oracle=len(rows)*len(F),mul_checks=checks,hw=hw,mod=hex(p),mu=hex(mu),poly_bytes=L.poly_bytes(),poly_init_ns=pi,control_init_ns=init)),flush=True)
for n in ns:
 xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=16;raw=[[] for _ in F]
 for j in range(11):
  order=list(range(len(F)));r.shuffle(order)
  for k in order:
   z=U();f=L.measure if k<2 else L.poly_measure;mode=(0,3,0,1)[k];elapsed=f(mode,n,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
   if j>=4:raw[k].append(elapsed/(len(xs)*reps))
 print('S184_RAW',json.dumps(dict(n=n,ns=raw)),flush=True)
