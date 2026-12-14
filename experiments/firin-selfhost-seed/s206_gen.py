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
def generate():
 out=[]
 for f in (step,inv):
  m=[f(1<<i) for i in range(64)]
  for _ in range(64):out.extend(m);m=[apply(m,x) for x in m]
 return struct.pack('<8192Q',*out)
if __name__=='__main__':Path('matrix206.bin').write_bytes(generate())
