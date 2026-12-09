/* R07 bounded modulo recurrence model; diagnostic only. Run with Node.js. */
const U=1n<<64n,M=U-1n;
function step(t,a,i,m){return ((t^a)+i&M)%m;}

function direct(n,a,m,i,t){
    if(i>=n)return {i,t,trap:false};
    if(m===0n)return {i,t,trap:true};
    while(i<n){t=step(t,a,i,m);i++;}
    return {i,t,trap:false};
}

function width(m){let b=1n;while(b<m)b<<=1n;return b;}

function cycle(n,a,m,i,t){
    if(i>=n)return {i,t,trap:false};
    if(m===0n)return {i,t,trap:true};
    // Deliberately bounded opt-in model: other divisors fall back.
    if(m>257n)return null;
    t=step(t,a,i,m);i++;
    if(i>=n)return {i,t,trap:false};
    if(m===1n)return {i:n,t:0n,trap:false};
    const b=width(m),hi=a&~(b-1n),safe=U-hi-b+1n,all=U-hi;
    function region(end,wrapped){
        if(i>=end)return;
        const seen=new Map(),mm=Number(m),correction=wrapped?U%m:0n;
        let phase=i%m;
        while(i<end){
            const key=Number(t)*mm+Number(phase);
            if(seen.has(key)){
                const length=i-seen.get(key),skip=(end-i)/length;
                if(skip){i+=skip*length;continue;}
            }else seen.set(key,i);
            t=(((t^a)%m+phase+m-correction)%m);
            i++;phase++;if(phase===m)phase=0n;
        }
    }
    region(n<safe?n:safe,false);
    while(i<n&&i<all){t=step(t,a,i,m);i++;}
    region(n,true);
    return {i,t,trap:false};
}

function oracle(n,a,m,i,t){
    if(i>=n||m===0n)return direct(n,a,m,i,t);
    if(m>257n)return null;
    t=step(t,a,i,m);i++;
    if(i>=n)return {i,t,trap:false};
    const b=width(m),hi=a&~(b-1n),safe=U-hi-b+1n,all=U-hi;
    function region(end){
        if(i>=end)return;
        let len=end-i;
        if(len>=m){
            let map=Array.from({length:Number(m)},(_,v)=>{
                let z=BigInt(v);
                for(let k=0n;k<m;k++)z=step(z,a,i+k,m);
                return Number(z);
            });
            let count=len/m,x=Number(t);
            while(count){if(count&1n)x=map[x];count>>=1n;if(count)map=map.map(v=>map[v]);}
            t=BigInt(x);i+=len/m*m;
        }
        while(i<end){t=step(t,a,i,m);i++;}
    }
    region(n<safe?n:safe);
    while(i<n&&i<all){t=step(t,a,i,m);i++;}
    region(n);
    return {i,t,trap:false};
}

function run(){
    let seed=0x8c91db728ea12465n;
    function rand(){seed^=(seed<<13n)&M;seed^=seed>>7n;seed^=(seed<<17n)&M;return seed;}
    let diff=0,large=0,split=0,edge=0;
    function eq(x,y){if(x===null||y===null){if(x!==y)throw Error("fallback");return;}if(x.i!==y.i||x.t!==y.t||x.trap!==y.trap)throw Error("mismatch");}
    for(const m of [0n,1n,2n,3n,5n,6n,7n,9n,10n,17n,31n,127n,257n]){
        for(let j=0;j<300;j++){
            const a=rand(),t=rand();
            const b=width(m||1n),cut=U-(a&~(b-1n));
            const raw=j%3===0?cut-BigInt(j%300):j%3===1?rand():BigInt(j);
            const i=raw<0n?0n:raw>M?M:raw;
            const end=i+BigInt(j%129),n=end>M?M:end;
            eq(cycle(n,a,m,i,t),direct(n,a,m,i,t));diff++;
        }
    }
    for(const m of [1n,2n,3n,5n,6n,7n,9n,10n,17n,31n,127n,257n]){
        for(const a of [0n,1n,M,M-1n,1n<<63n,(1n<<63n)-1n,rand()]){
            const b=width(m),cut=U-(a&~(b-1n));
            for(const d of [-2n,-1n,0n,1n,2n]){
                const v=cut+d, i=v<0n?0n:v>M?M:v,n=i+300n>M?M:i+300n;
                eq(cycle(n,a,m,i,rand()),oracle(n,a,m,i,seed));edge++;
            }
        }
    }
    for(let j=0;j<360;j++){
        const m=[1n,3n,5n,6n,7n,9n,10n,17n,31n,127n,257n][j%11],a=rand(),t=rand(),n=M-BigInt(j),i=BigInt(j);
        const got=cycle(n,a,m,i,t);eq(got,oracle(n,a,m,i,t));large++;
        const mid=i+(n-i)/2n,first=cycle(mid,a,m,i,t);eq(cycle(n,a,m,mid,first.t),got);split++;
    }
    eq(cycle(0n,2n,0n,0n,7n),direct(0n,2n,0n,0n,7n));edge++;
    eq(cycle(1n,2n,0n,0n,7n),direct(1n,2n,0n,0n,7n));edge++;
    if(cycle(10n,1n,65537n,0n,7n)!==null)throw Error("wide fallback");
    return {diff,large,split,edge,fallback:1,total:diff+large+split+edge+1};
}
console.log(JSON.stringify(run()));
