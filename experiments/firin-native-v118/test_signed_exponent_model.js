/* R06 signed nonadjacent exponent model; diagnostic, no timing or native claim. */
const MASK=(1n<<64n)-1n;
function pop(x){let n=0;while(x){x&=x-1n;n++;}return n;}

function naf(n){const triple=3n*n,diff=triple^n;return [(triple&diff)>>1n,(n&diff)>>1n];}

function greedy(n){let p=0n,m=0n,k=0n;while(n){if(n&1n){if((n&3n)===1n){p|=1n<<k;n-=1n;}else{m|=1n<<k;n+=1n;}}n>>=1n;k++;}return [p,m];}

function cost(pair){return pop(pair[0])+pop(pair[1]);}

function select(n){const back=MASK-n, a=naf(n),b=naf(back);const variants=[[n,0n],[0n,back],a,[b[1],b[0]]];return variants.reduce((best,v)=>cost(v)<cost(best)?v:best);}

function step(x){x^=(x<<13n)&MASK;x^=x>>7n;x^=(x<<17n)&MASK;return x&MASK;}

function inverse(x){for(const k of [17n,34n])x^=(x<<k)&MASK;for(const k of [7n,14n,28n,56n])x^=x>>k;for(const k of [13n,26n,52n])x^=(x<<k)&MASK;return x&MASK;}

function apply(cols,x){let r=0n;for(let i=0;i<64;i++)if((x>>BigInt(i))&1n)r^=cols[i];return r;}

function powers(fn){let a=Array.from({length:64},(_,i)=>fn(1n<<BigInt(i))),r=[a];for(let i=1;i<=64;i++){a=a.map(x=>apply(a,x));r.push(a);}return r;}

function jump(p,x,n){let j=0;while(n){if(n&1n)x=apply(p[j],x);n>>=1n;j++;}return x;}

function run(){
    let seed=0x3e19a7254f812db9n;
    function rand(){seed=step(seed);return seed;}
    let recodings=0,randomCases=0,jumpChecks=0,improved=0,tied=0,oldTotal=0,newTotal=0,maxReduction=0;
    function check(n){
        const a=naf(n),g=greedy(n);
        if(a[0]!==g[0]||a[1]!==g[1]||a[0]-a[1]!==n||(a[0]&a[1])!==0n)throw Error("NAF mismatch");
        const bits=a[0]|a[1];if(bits&(bits>>1n))throw Error("adjacent signed digit");
        const v=select(n),diff=v[0]-v[1]-n;
        if(diff%MASK!==0n||cost(v)>Math.min(pop(n),pop(MASK-n)))throw Error("selector mismatch");
        recodings++;
        return v;
    }
    for(let n=0n;n<65536n;n++)check(n);
    const f=powers(step),b=powers(inverse);
    // Prove the wrap used by the candidate for this exact linear map.
    for(let i=0;i<64;i++){
        const x=1n<<BigInt(i);
        if(f[64][i]!==f[0][i]||b[64][i]!==b[0][i]||jump(f,x,MASK)!==x||apply(f[0],b[0][i])!==x)throw Error("period/inverse");
    }
    function checkJump(n,x){const [p,m]=check(n);if(jump(b,jump(f,x,p),m)!==jump(f,x,n))throw Error("matrix jump");jumpChecks++;}
    const edges=new Set([0n,1n,2n,3n,MASK,MASK-1n,MASK-33n,32749n,0x5555555555555555n,0xaaaaaaaaaaaaaaaan,0xf0f0f0f0f0f0f0f0n]);
    for(let k=0;k<64;k++){const p=1n<<BigInt(k);for(const d of [-33n,-1n,0n,1n,33n])if(p+d>=0n&&p+d<=MASK)edges.add(p+d);}
    for(const n of edges)checkJump(n,rand());
    for(let i=0;i<10000;i++){const n=rand(),v=check(n),old=Math.min(pop(n),pop(MASK-n)),now=cost(v);oldTotal+=old;newTotal+=now;randomCases++;if(now<old)improved++;else tied++;maxReduction=Math.max(maxReduction,old-now);if(i<512)checkJump(n,rand());}
    return {recodings,randomCases,jumpChecks,periodBasisChecks:64,improved,tied,oldTotal,newTotal,maxReduction};
}
console.log(JSON.stringify(run()));
