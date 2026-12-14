from pathlib import Path
import ctypes,random,time,statistics
L=ctypes.CDLL(str(Path('floor.so').resolve()));fs=[]
for name in ('base','floor_plain','floor_reflect','floor_mask'):
 f=getattr(L,name);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;fs.append(f)
M=2**64-1
r=random.Random(17901)
def oracle(n,m,a,b):
 s=0
 while True:
  q,a=divmod(a,m);s+=n*(n-1)//2*q
  q,b=divmod(b,m);s+=n*q
  y=a*n+b
  if y<m:return s
  n,b=divmod(y,m);m,a=a,m
rows=[tuple(r.getrandbits(64) for _ in range(3)) for _ in range(2048)];rows += [(r.randrange(32770),r.getrandbits(64),r.getrandbits(64)) for _ in range(2048)]
for n,x,a in rows:
 want=sum((oracle(n,1<<b,a,x)&1)<<b for b in range(64))
 for f in fs: assert f(n,x,a)==want,(n,x,a,f.__name__,want,f(n,x,a))
print('FLOOR_ORACLE',len(rows)*4,'PASS')
for n in (32749,1048576,4194304,16777216,1<<40):
 for a in (22,0x9e3779b97f4a7c15,0x123456789abcdef,-0x123456789abcdef&M):
  inp=[(n,r.getrandbits(64),a) for _ in range(128)];samples=[[] for _ in fs]
  for j in range(9):
   order=list(range(4));r.shuffle(order)
   for k in order:
    f=fs[k];start=time.perf_counter_ns();z=0
    for v in inp:z^=f(*v)
    ns=time.perf_counter_ns()-start
    if j>=2:samples[k].append(ns/len(inp))
  print('FLOOR_RAW',n,hex(a),samples)
