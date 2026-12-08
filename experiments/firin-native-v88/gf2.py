"""Independent GF(2) 64-bit linear map oracle, not native lowering."""
import random
MASK=(1<<64)-1
def step(x):
    x^=(x<<13)&MASK;x^=x>>7;x^=(x<<17)&MASK
    return x
def apply(columns,x):
    y=0
    while x:
        b=x&-x;y^=columns[b.bit_length()-1];x^=b
    return y
def compose(a,b):return tuple(apply(a,x) for x in b)
def power(columns,n):
    result=tuple(1<<i for i in range(64))
    while n:
        if n&1:result=compose(columns,result)
        n>>=1
        if n:columns=compose(columns,columns)
    return result
def main():
    rng=random.Random(88089);cols=tuple(step(1<<i) for i in range(64));checks=0
    for n in (0,1,2,3,7,31,64,127,255,1024,4096):
        p=power(cols,n)
        for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(32)]):
            y=x
            for _ in range(n):y=step(y)
            assert apply(p,x)==y;checks+=1
    for n in (1<<63,MASK,1<<40):
        a=power(cols,n);b=power(cols,n-1)
        for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(32)]):
            assert apply(a,x)==step(apply(b,x));checks+=1
    print('V88_GF2_REPORT',checks,'PASS (mathematical only)')
if __name__=='__main__':main()
