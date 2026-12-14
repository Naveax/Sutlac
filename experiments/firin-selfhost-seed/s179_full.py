from pathlib import Path
import ctypes,random
lib=ctypes.CDLL(str(Path('probe.so').resolve()));fs=[];abi=[]
for n in ('base','branch','cmov','parity'):
 f=getattr(lib,n);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;fs.append(f)
 f=getattr(lib,'abi_'+n);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_int;abi.append(f)
M=2**64-1
# Independent unbounded integer floor sum.
def floor(n,m,a,b):
 s=0
 while True:
  q,a=divmod(a,m);s+=n*(n-1)//2*q
  q,b=divmod(b,m);s+=n*q
  y=a*n+b
  if y<m:return s
  n,b=divmod(y,m);m,a=a,m
r=random.Random(179);rows=set()
for n in (0,1,2,3,255,256,32768,32769,2**32,2**63,M-1,M):
 for k in range(64):
  for a in (1<<k,(-(1<<k))&M):rows.add((n,r.getrandbits(64),a))
for _ in range(512):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
assert len(rows)==2048
for row in sorted(rows):
 n,x,a=row;want=sum((floor(n,1<<b,a,x)&1)<<b for b in range(64))
 for f,g in zip(fs,abi):assert f(*row)==want,(row,want);assert g(*row)==1,row
print('FULL_U64',len(rows),'ORACLE',len(rows)*4,'ABI',len(rows)*4,'PASS')
