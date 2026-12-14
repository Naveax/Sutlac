"""Deterministic native linear maps; no runtime initialization."""
from pathlib import Path
import struct
M=(1<<64)-1
def step(x):
 x^=(x<<13)&M;x^=x>>7;x^=(x<<17)&M;return x
def inv(x):
 for k in (17,34):x^=(x<<k)&M
 for k in (7,14,28,56):x^=x>>k
 for k in (13,26,52):x^=(x<<k)&M
 return x
def apply(m,x):
 z=0
 while x:
  v=x&-x;z^=m[v.bit_length()-1];x^=v
 return z
def generate(w,b):
 out=[]
 for f in (step,inv):
  p=[f(1<<i) for i in range(64)]
  for k in range(64//w):
   m=[1<<i for i in range(64)]
   for j in range(1<<w):
    for i in range(64//b):
     row=[0]
     for bit in range(b):row += [x^m[i*b+bit] for x in row]
     out+=row
    m=[apply(p,x) for x in m]
   p=m
 return struct.pack('<'+'Q'*len(out),*out)
if __name__=='__main__':
 for w,b in ((2,4),(4,4),(2,8)):
  Path(f'map{w}{b}.bin').write_bytes(generate(w,b))
