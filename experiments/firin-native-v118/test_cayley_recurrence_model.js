/* R08: Cayley-Hamilton two-coefficient recurrence model. Not a timing claim. */
const M=(1n<<64n)-1n;
function w(x){return x&M}

function product(x,y,tr,det){const [a,b]=x,[c,d]=y;const ac=w(a*c);return [w(tr*ac+a*d+b*c),w(b*d-det*ac)];}

function square(x,tr,det){const [a,b]=x,aa=w(a*a);return [w(tr*aa+2n*a*b),w(b*b-det*aa)]}

function coeff(n,tr,det){let r=[0n,1n],p=[1n,0n];while(n){if(n&1n)r=product(r,p,tr,det);n>>=1n;if(n)p=square(p,tr,det)}return r}

function candidate(n,a,b,c=0n,fib=false){if(!n)return [a,b,c];if(fib){const [u,v]=coeff(n,1n,-1n);const x=w((u+v)*a+u*b),y=w(u*a+v*b);return [x,y,y]}const [u,v]=coeff(n,9n,15n),x=w(a+4n),y=w(b-1n);return [w(u*w(3n*x+y)+v*x-4n),w(u*w(3n*x+6n*y)+v*y+1n),c]}

function direct(n,a,b,c=0n,fib=false){while(n--){if(fib){c=a;a=w(a+b);b=c}else{a=w(3n*a+b+7n);b=w(5n*b+a)}}return [a,b,c]}

function mul(a,b){let c=Array.from({length:3},()=>[0n,0n,0n]);for(let i=0;i<3;i++)for(let j=0;j<3;j++)for(let k=0;k<3;k++)c[i][j]=w(c[i][j]+a[i][k]*b[k][j]);return c}

function oracle(n,a,b,c=0n,fib=false){if(!n)return [a,b,c];let p=fib?[[1n,1n,0n],[1n,0n,0n],[0n,0n,1n]]:[[3n,1n,7n],[3n,6n,7n],[0n,0n,1n]],v=[a,b,1n];while(n){if(n&1n)v=p.map(row=>w(row.reduce((s,x,i)=>s+x*v[i],0n)));n>>=1n;if(n)p=mul(p,p)}return [v[0],v[1],fib?v[1]:c]}

function run(){let seed=0x91eada2375b5cd31n;function rand(){seed^=w(seed<<13n);seed^=seed>>7n;seed=w(seed^(seed<<17n));return seed}
let small=0,large=0,split=0,edge=0,squares=0;function eq(a,b){if(a.some((x,i)=>x!==b[i]))throw Error("recurrence mismatch "+a+" != "+b)}
for(const fib of [false,true]){
for(let j=0;j<4096;j++){const n=BigInt(j%257),a=rand(),b=rand(),c=rand();eq(candidate(n,a,b,c,fib),direct(n,a,b,c,fib));small++}
for(let j=0;j<1024;j++){const n=rand(),a=rand(),b=rand(),c=rand();eq(candidate(n,a,b,c,fib),oracle(n,a,b,c,fib));large++;const k=n/2n,q=candidate(k,a,b,c,fib);eq(candidate(n-k,...q,fib),candidate(n,a,b,c,fib));split++}
for(let k=0n;k<64n;k++)for(const d of [-1n,0n,1n]){const n=(1n<<k)+d;if(n<0n||n>M)continue;const a=rand(),b=rand(),c=rand();eq(candidate(n,a,b,c,fib),oracle(n,a,b,c,fib));edge++}
for(let j=0;j<2048;j++){const x=[rand(),rand()],tr=fib?1n:9n,det=fib?-1n:15n;eq(square(x,tr,det),product(x,x,tr,det));squares++}
}
return {small,large,split,edge,squares,total:small+large+split+edge+squares};}
console.log(JSON.stringify(run()));
