"""Independent checks of the new reference algorithms (not a timing gate)."""
import random
MASK=(1<<64)-1
def main():
    rng=random.Random(90090);checks=0
    for _ in range(2048):
        n,a,b,c,e,f=(rng.getrandbits(64) for j in range(6));count=rng.choice((1,8,32,128))
        for alias in (False,True):
            idx=3;other=idx if alias else 7;x=[0]*16;x[idx]=c;t=n;v=n;value=c;nextv=f if alias else c
            for j in range(count):
                t=((t+x[idx])&MASK)^x[idx];t=(t+e)&MASK;x[other]=f;t^=x[idx]
                v=(((v+value)&MASK)^value);v=((v+e)&MASK)^nextv;value=nextv
            assert t==v;checks+=1
        for k,expected,fn in [(32,(a+b)*(32*n+496),lambda i:i*(a+b)),(32,32*n*n+992*n+10416-32*a*a,lambda i:(i-a)*(i+a)),(32,4*a*(32*n+496),lambda i:4*i*a),(128,(a+b)*(128*n+8128),lambda i:i*(a+b))]:
            assert sum(fn(n+i) for i in range(k))&MASK==expected&MASK;checks+=1
        k=rng.randrange(4097);tri=k*(k-1)//2
        assert (7+sum(i*a+b for i in range(k)))&MASK==(7+k*b+a*tri)&MASK;checks+=1
    print('V90_REFERENCE_MATH',checks,'PASS')
if __name__=='__main__':main()
