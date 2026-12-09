/* R04 single-store virtual-cell diagnostic model. Run with Node.js.
 * No frozen benchmark, compiler output, or acceptance metric modified. */
const MASK=(1n<<64n)-1n;
function pow64(x,n){
    let p=1n;
    while(n){if(n&1n)p=p*x&MASK;x=x*x&MASK;n>>=1n;}
    return p;
}

function candidate(length,writeKey,readKey,value,start,limit,acc,op){
    // The original store executes even when the consumer has zero trips.
    if(writeKey>=length)return [76];
    if(start>=limit)return [0,start,acc];
    if(readKey>=length)return [76];
    const cell=writeKey===readKey?value:0n,count=limit-start;
    if(op==="+")acc=(acc+count*cell)&MASK;
    else if(op==="-")acc=(acc-count*cell)&MASK;
    else if(op==="^")acc^=(count&1n)?cell:0n;
    else if(op==="*")acc=acc*pow64(cell,count)&MASK;
    else throw Error("unsupported operation");
    return [0,limit,acc];
}

function physical(length,writeKey,readKey,value,start,limit,acc,op){
    const cells=Array(Number(length)).fill(0n);
    if(writeKey>=length)return [76];
    cells[Number(writeKey)]=value;
    let i=start;
    for(;i<limit;i++){
        if(readKey>=length)return [76];
        const v=cells[Number(readKey)];
        if(op==="+")acc=(acc+v)&MASK;
        else if(op==="-")acc=(acc-v)&MASK;
        else if(op==="^")acc^=v;
        else if(op==="*")acc=acc*v&MASK;
        else throw Error("unsupported operation");
    }
    return [0,i,acc];
}

function run(){
    let rng=0x87ac5b123456789fn;
    function rand(){rng^=rng<<13n;rng&=MASK;rng^=rng>>7n;rng^=rng<<17n;rng&=MASK;return rng;}
    const ops=["+","-","^","*"];
    let differential=0,invariants=0;
    function check(args){
        const a=candidate(...args),b=physical(...args);
        if(a.length!==b.length||a.some((v,i)=>v!==b[i]))throw Error("differential mismatch "+args.join(","));
        differential++;
    }
    for(const len of [1n,2n,3n,4n,16n]){
        const keys=[...Array(Number(len)+1)].map((_,i)=>BigInt(i)).concat(MASK);
        for(const w of keys)for(const r of keys)
            for(const start of [0n,1n,2n,8n,MASK])
                for(const end of [0n,1n,2n,7n,9n])
                    for(const op of ops)check([len,w,r,MASK-2n,start,end,MASK-1n,op]);
    }
    for(let i=0;i<10000;i++){
        const len=1n+rand()%128n,w=rand()%(len+1n),r=rand()%(len+1n);
        const start=rand()%17n,end=rand()%65n,value=rand(),acc=rand();
        for(const op of ops)check([len,w,r,value,start,end,acc,op]);
    }
    // Full-width count and nonzero starting index: split composition.
    // Repeated store is observationally harmless because the consumer is read-only.
    for(let i=0;i<10000;i++){
        const len=16n,w=rand()%len,r=rand()%len,v=rand(),acc=rand();
        const start=rand()>>1n,end=start+((MASK-start)&rand()),mid=start+(end-start)/2n;
        for(const op of ops){
            const whole=candidate(len,w,r,v,start,end,acc,op);
            const first=candidate(len,w,r,v,start,mid,acc,op);
            const second=candidate(len,w,r,v,mid,end,first[2],op);
            if(whole.some((x,j)=>x!==second[j]))throw Error("split invariant");
            invariants++;
        }
    }
    // Explicit maximum-count edge cases (independent expected results).
    const maxChecks=[
        [[1n,0n,0n,1n,0n,MASK,7n,"+"],[0,MASK,6n]],
        [[1n,0n,0n,1n,0n,MASK,7n,"-"],[0,MASK,8n]],
        [[1n,0n,0n,MASK,0n,MASK,7n,"^"],[0,MASK,7n^MASK]],
        [[1n,0n,0n,MASK,0n,MASK,7n,"*"],[0,MASK,(-7n)&MASK]],
        [[1n,1n,0n,0n,MASK,0n,7n,"+"],[76]],
        [[1n,0n,1n,0n,MASK,0n,7n,"+"],[0,MASK,7n]]
    ];
    for(const [args,want] of maxChecks){
        const got=candidate(...args);
        if(got.length!==want.length||got.some((x,j)=>x!==want[j]))throw Error("max-count edge");
        invariants++;
    }
    return {differential,invariants,total:differential+invariants};
}
console.log(JSON.stringify(run()));
