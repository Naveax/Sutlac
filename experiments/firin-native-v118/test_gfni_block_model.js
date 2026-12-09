/* R05 GFNI-compatible 8x8 block representation diagnostic; no CPU instruction or speed claim. Run with Node.js. */
const MASK=(1n<<64n)-1n,RED=0x013ed4a358913201n;
function step(x){x^=(x<<13n)&MASK;x^=x>>7n;x^=(x<<17n)&MASK;return x&MASK;}

function mul(a,b){let r=0n;while(b){if(b&1n)r^=a;b>>=1n;a=((a<<1n)&MASK)^((a>>63n)?RED:0n);}return r;}

function apply(cols,x){let r=0n;for(let i=0;i<64;i++)if((x>>BigInt(i))&1n)r^=cols[i];return r;}

function basis(){
    const dec=[],enc=[],piv=Array(64).fill(0n),coord=Array(64).fill(0n);
    let x=1n;
    for(let i=0;i<64;i++){
        dec.push(x);let y=x,c=1n<<BigInt(i);
        for(let k=0;k<64;k++)if((y>>BigInt(k))&1n){
            if(!piv[k]){piv[k]=y;coord[k]=c;break;}y^=piv[k];c^=coord[k];
        }
        if(!y)throw Error("rank");x=step(x);
    }
    if(apply(dec,RED)!==x)throw Error("polynomial relation");
    for(let i=0;i<64;i++){
        let y=1n<<BigInt(i),c=0n;
        for(let k=0;k<64;k++)if((y>>BigInt(k))&1n){if(!piv[k])throw Error("inverse");y^=piv[k];c^=coord[k];}
        if(y)throw Error("inverse remainder");enc.push(c);
    }
    return {enc,dec};
}

function blockify(cols){
    const blocks=[];
    for(let j=0;j<8;j++){
        const row=[];
        for(let o=0;o<8;o++){
            let m=0n;
            for(let r=0;r<8;r++){
                let b=0;
                for(let c=0;c<8;c++)b|=Number((cols[8*j+c]>>BigInt(8*o+r))&1n)<<c;
                m|=BigInt(b)<<BigInt(8*(7-r));
            }
            row.push(m);
        }
        blocks.push(row);
    }
    return blocks;
}

function affine(byte,m){
    let r=0;
    for(let i=0;i<8;i++){
        let b=byte&Number((m>>BigInt(8*(7-i)))&255n);
        b^=b>>4;b^=b>>2;b^=b>>1;
        r|=(b&1)<<i;
    }
    return r;
}

function blocked(blocks,x){
    let r=0n;
    for(let j=0;j<8;j++){
        const b=Number((x>>BigInt(8*j))&255n);
        for(let o=0;o<8;o++)r^=BigInt(affine(b,blocks[j][o]))<<BigInt(8*o);
    }
    return r;
}

function power(n){let r=1n,a=2n;while(n){if(n&1n)r=mul(r,a);n>>=1n;if(n)a=mul(a,a);}return r;}

function jumpColumns(){
    let p=Array.from({length:64},(_,i)=>step(1n<<BigInt(i))),out=[p];
    for(let i=1;i<64;i++){p=p.map(x=>apply(p,x));out.push(p);}
    return out;
}

function jump(p,x,n){let i=0;while(n){if(n&1n)x=apply(p[i],x);n>>=1n;i++;}return x;}

function run(){
    const {enc,dec}=basis(),e=blockify(enc),d=blockify(dec),p=jumpColumns();
    let state=0x123456789abcdefn;
    function rand(){state=step(state);return state;}
    let transforms=0,jumps=0,byteChecks=0;
    // Independently derive each block's expected byte from columns.
    for(const [cols,b] of [[enc,e],[dec,d]])for(let j=0;j<8;j++)for(let o=0;o<8;o++)for(let v=0;v<256;v++){
        const want=Number((apply(cols,BigInt(v)<<BigInt(8*j))>>BigInt(8*o))&255n);
        if(affine(v,b[j][o])!==want)throw Error("block mismatch");byteChecks++;
    }
    function check(x){
        const z=blocked(e,x);
        if(z!==apply(enc,x)||blocked(d,z)!==x||blocked(d,x)!==apply(dec,x))throw Error("transform mismatch");
        transforms++;
    }
    for(let i=0;i<64;i++)check(1n<<BigInt(i));
    for(const x of [0n,1n,MASK,1n<<63n])check(x);
    for(let i=0;i<2000;i++)check(rand());
    function checkJump(x,n){
        const got=blocked(d,mul(blocked(e,x),power(n)));
        if(got!==jump(p,x,n))throw Error("jump mismatch "+n);
        jumps++;
    }
    const exponents=new Set([0n,1n,2n,7n,127n,32749n,MASK]);
    for(let k=0;k<64;k++){
        const v=1n<<BigInt(k);
        for(const delta of [-1n,0n,1n])if(v+delta>=0n&&v+delta<=MASK)exponents.add(v+delta);
    }
    for(const n of exponents)for(const x of [0n,1n,MASK,rand()])checkJump(x,n);
    for(let i=0;i<256;i++)checkJump(rand(),rand());
    return {byteChecks,transforms,jumps,total:byteChecks+transforms+jumps,bytesPerDirection:512};
}
console.log(JSON.stringify(run()));
