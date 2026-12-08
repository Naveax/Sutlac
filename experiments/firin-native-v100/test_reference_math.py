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
    for _ in range(512):
        n=rng.randrange(2049);a=rng.getrandbits(64);b=rng.getrandbits(64)
        arr=[((i*i)^a)+b&MASK for i in range(2048)]
        arr2=[((i*i)^b)+a&MASK for i in range(2048)]
        for same in (True,False):
            u=11
            for x in (arr if same else arr2)[:n]:u^=x
            want=((7+sum(arr[:n]))&MASK)^u
            t=7;v=11
            for i in range(n):t=(t+arr[i])&MASK;v^=arr[i] if same else arr2[i]
            assert t^v==want;checks+=1
        t=7;flag=3
        for _ in range(8):
            for _ in range(n):
                t=(t+a if flag==3 else t*19)&MASK;flag=4
        assert t==(7 if not n else (7+a)*pow(19,8*n-1,1<<64)&MASK);checks+=1
        t=7
        for _ in range(8*n):t=(t+a)&MASK
        assert t==(7+8*n*a)&MASK;checks+=1
        x=a
        for _ in range(64):t=(x+1)&MASK;x=(x+t)&MASK
        assert t==((a+1)<<63)&MASK;checks+=1
    print('V100_REFERENCE_MATH',checks,'PASS')
if __name__=='__main__':main()
