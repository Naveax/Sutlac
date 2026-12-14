"""Deterministic coefficients; independent matrix proof is in s199_test.py."""
from pathlib import Path
import struct
M=(1<<64)-1;P=0x13ed4a358913201

def mul(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a=((a<<1)&M)^(P*(a>>63))
 return z

def tables(w):
 out=[]
 for v in (2,(P>>1)|(1<<63)):
  for _ in range(64//w):
   t=[1]
   for _ in range((1<<w)-1):t.append(mul(t[-1],v))
   out+=t;v=mul(t[-1],v)
 return out
if __name__=='__main__':
 for w in (2,4):
  t=tables(w);Path(f'coeff{w}.bin').write_bytes(struct.pack('<'+'Q'*len(t),*t))
