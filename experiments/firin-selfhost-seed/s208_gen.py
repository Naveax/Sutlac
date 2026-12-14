from pathlib import Path
import struct
M=(1<<64)-1; P=0x13ed4a358913201

def mul(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a=((a<<1)&M)^(P*(a>>63))
 return z

def generate(w):
 out=[]
 for v in (2,(P>>1)|(1<<63)):
  for _ in range((64+w-1)//w):
   p=1
   for j in range(1,1<<w):p=mul(p,v);out.append(p)
   v=mul(p,v)
 return struct.pack('<'+'Q'*len(out),*out)
if __name__=='__main__':
 for w in (2,3,4):Path(f'compact{w}.bin').write_bytes(generate(w))
