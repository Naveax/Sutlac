"""Independent low-bit period identity verification, including u64 overflow."""
import random
from test_v116 import floors
def prediction(n,a,width):
    if n&1:return 0,0
    if not a:return width,0
    k=(n&-n).bit_length()-1
    v=(a&-a).bit_length()-1
    return min(width,k+v),(1<<v if k==1 else 0)
def odd_prediction(n,a,b,width):
    mask=(1<<width)-1
    correction=0
    if n&1:
        if n&2:
            correction=(b+n*a)&mask
            n+=1
        else:
            n-=1
            correction=(b+n*a)&mask
    if n==0:
        return width,correction
    bits,want=prediction(n,a,width)
    return bits,(want^correction)&((1<<bits)-1)
def rounded_prediction(n,a,b,width,block):
    mask=(1<<width)-1
    residue=n&(block-1)
    adjusted=n-residue if residue<=block//2 else n+block-residue
    correction=0
    for i in range(min(n,adjusted),max(n,adjusted)):
        correction^=(b+i*a)&mask
    if not adjusted:return width,correction
    bits,want=prediction(adjusted,a,width)
    return bits,(want^correction)&((1<<bits)-1)
def main():
    exhaustive=wide=odd_exhaustive=odd_wide=rounded=rounded_wide=0
    for width in range(1,7):
        modulus=1<<width;mask=modulus-1
        for a in range(modulus):
            for b in range(modulus):
                xor=0
                for n in range(1,modulus+1):
                    xor^=(b+(n-1)*a)&mask
                    bits,want=prediction(n,a,width)
                    assert xor&((1<<bits)-1)==want,(width,n,a,b,xor,bits,want)
                    exhaustive+=1
                    bits,want=odd_prediction(n,a,b,width)
                    assert xor&((1<<bits)-1)==want,(width,n,a,b,xor,bits,want)
                    odd_exhaustive+=1
                    for block in (8,16):
                        bits,want=rounded_prediction(n,a,b,width,block)
                        assert xor&((1<<bits)-1)==want,(width,n,a,b,block,bits,want)
                        rounded+=1
    rng=random.Random(116300)
    for _ in range(8192):
        n=(rng.getrandbits(64)|1)<<rng.randrange(64)&((1<<64)-1)
        if not n:n=1
        a=(rng.getrandbits(64)|1)<<rng.randrange(64)&((1<<64)-1)
        if rng.randrange(16)==0:a=0
        b=rng.getrandbits(64)
        bits,want=prediction(n,a,64)
        exact=sum((floors(n,1<<j,a,b)&1)<<j for j in range(bits))
        assert exact==want,(n,a,b,bits,want,exact)
        wide+=1
    for i in range(8192):
        k=rng.randrange(2,65)
        center=(rng.getrandbits(64-k)<<k)|(1<<k if k<64 else 0)
        n=(center+(-1 if i&1 else 1))&((1<<64)-1)
        a=(rng.getrandbits(64)<<rng.randrange(64))&((1<<64)-1)
        b=rng.getrandbits(64)
        bits,want=odd_prediction(n,a,b,64)
        exact=sum((floors(n,1<<j,a,b)&1)<<j for j in range(bits))
        assert exact==want,(n,a,b,bits,want,exact)
        odd_wide+=1
    for i in range(8192):
        n=(rng.getrandbits(64) if i%2 else ((1<<64)-1-i%16))
        a=rng.getrandbits(64);b=rng.getrandbits(64)
        for block in (8,16):
            bits,want=rounded_prediction(n,a,b,64,block)
            exact=sum((floors(n,1<<j,a,b)&1)<<j for j in range(bits))
            assert exact==want,(n,a,b,block,bits,want,exact)
            rounded_wide+=1
    print('ROUNDED_PERIOD_IDENTITY_REPORT',rounded,rounded_wide,'PASS',flush=True)
    print('ODD_PERIOD_IDENTITY_REPORT',odd_exhaustive,odd_wide,'PASS',flush=True)
    print('PERIOD_IDENTITY_REPORT',exhaustive,wide,'PASS',flush=True)
if __name__=='__main__':main()
