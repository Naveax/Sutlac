from pathlib import Path
import struct
from s200_gen import step,inv,apply

def compact3():
 out=[]
 for f in (step,inv):
  p=[f(1<<i) for i in range(64)]
  for k in range(22):
   m=[1<<i for i in range(64)]
   for digit in range(1,8):
    m=[apply(p,x) for x in m]
    for pos in range(16):
     row=[0]
     for bit in range(4):row += [x^m[4*pos+bit] for x in row]
     out+=row
   p=[apply(p,x) for x in m]
 return struct.pack('<'+'Q'*len(out),*out)
if __name__=='__main__':Path('map34c.bin').write_bytes(compact3())
