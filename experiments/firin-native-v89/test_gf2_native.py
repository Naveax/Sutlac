import ctypes as C,os,pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v88'))
from gf2 import step,compose,power,apply,MASK
def main():
    rng=random.Random(89091);checks=0
    with tempfile.TemporaryDirectory() as t:
        so=pathlib.Path(t)/'gf.so'
        subprocess.run([os.getenv('CC','cc'),'-O3','-shared','-fPIC',str(R/'gf2_native.c'),'-o',str(so)],check=True)
        lib=C.CDLL(str(so));f=lib.gf2_jump
        f.argtypes=[C.POINTER(C.c_uint64),C.c_uint64,C.c_uint64];f.restype=C.c_uint64
        base=tuple(step(1<<i) for i in range(64));m=base;flat=[]
        for _ in range(64):flat.extend(m);m=compose(m,m)
        tab=(C.c_uint64*4096)(*flat)
        for n in (0,1,2,3,7,8,127,255,1024,4096,1<<63,MASK,*[rng.getrandbits(64) for _ in range(64)]):
            oracle=power(base,n)
            for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(16)]):
                assert f(tab,n,x)==apply(oracle,x)
                if n<=4096:
                    y=x
                    for _ in range(n):y=step(y)
                    assert f(tab,n,x)==y
                checks+=1
        print('V89_GF2_NATIVE',checks,'PASS standalone C kernel; no Fırın lowering')
if __name__=='__main__':main()
