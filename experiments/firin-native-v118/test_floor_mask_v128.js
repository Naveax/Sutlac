/* V128 power-of-two first floor step, exact parity model. */
const M=(1n<<64n)-1n;
function floor(n,m,a,b){let z=0n;while(true){z+=(n*(n-1n)/2n)*(a/m)+n*(b/m);a%=m;b%=m;let y=a*n+b;if(y<m)return z&1n;n=y/m;b=y%m;[m,a]=[a,m]}}
function fast(n,j,a,b){let m=1n<<BigInt(j);let z=(((n&2n)?a:0n)^((n&1n)?b:0n))&m?1n:0n;a&=m-1n;b&=m-1n;let y=a*n+b;if(y<m)return z;return z^floor(y>>BigInt(j),a,m,y&(m-1n))}
function rnd(){seed=(seed^(seed<<13n))&M;seed^=seed>>7n;return seed=(seed^(seed<<17n))&M}
let seed=0x31415926b8e79a01n;
let count=0,edge=0;for(let i=0;i<1024;i++){let n=rnd(),a=rnd(),b=rnd();for(let j=0;j<64;j++){if(fast(n,j,a,b)!==floor(n,1n<<BigInt(j),a,b))throw Error('parity');count++}}
for(const n of [0n,1n,2n,3n,1048576n,1n<<63n,M-1n,M])for(const a of [0n,1n,2n,22n,1n<<63n,M])for(const b of [0n,1n,1n<<63n,M])for(let j=0;j<64;j++){if(fast(n,j,a,b)!==floor(n,1n<<BigInt(j),a,b))throw Error('edge');edge++}
console.log('V128_FLOOR_MASK_MODEL',count,edge,'PASS');
