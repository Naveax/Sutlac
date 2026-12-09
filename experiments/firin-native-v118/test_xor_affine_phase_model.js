/* R09 restricted XOR-affine phase model, not native or timing evidence. */
const M=(1n<<64n)-1n,H=1n<<63n,L=15n;
function w(x){return x&M}

function step(t,i,m,k){return w((t^k)*m+i)}

function direct(n,i,t,m,k){while(i<n){t=step(t,i,m,k);i++}return [i,t]}

function compose(a,b){return [w(a[0]*b[0]),w(a[0]*b[1]+a[1]),w(a[0]*b[2]+a[1]*b[3]+a[2]),w(a[3]+b[3])]}

function apply(a,i,t){return [w(i+a[3]),w(a[0]*t+a[1]*i+a[2])]}

function power(a,n){let r=[1n,0n,0n,0n];while(n){if(n&1n)r=compose(a,r);n>>=1n;if(n)a=compose(a,a)}return r}

function block(i,t,m,k,len){let a=[1n,0n,0n,0n],s=t&L,p=i&L;for(let j=0n;j<len;j++){const delta=w((s^(k&L))-s+(k&H));a=compose([m,1n,w(m*delta),1n],a);s=step(s,p,m,k)&L;p=(p+1n)&L}return [a,s]}

function candidate(n,i,t,m,k){if(i>=n)return [i,t];if(k&~(H|L))return null;const seen=new Map();while(i<n){const key=Number((t&L)*16n+(i&L));if(seen.has(key)){const len=i-seen.get(key),q=(n-i)/len;if(q){const [a,s]=block(i,t,m,k,len);if(s!==(t&L))throw Error("cycle");[i,t]=apply(power(a,q),i,t)}break}seen.set(key,i);t=step(t,i,m,k);i++}return direct(n,i,t,m,k)}

function mm(a,b){return a.map(row=>b[0].map((_,j)=>w(row.reduce((s,x,k)=>s+x*b[k][j],0n))))}

function oracle(n,i,t,m,k){if(i>=n)return [i,t];if(k&~(H|L))return null;
 let count=(n-i)/16n,phase=i&L;
 let maps=Array.from({length:16},(_,v)=>{let s=BigInt(v),p=phase,A=[[1n,0n,0n],[0n,1n,0n],[0n,0n,1n]];for(let j=0;j<16;j++){let d=(s^k)-s;A=mm([[m,1n,w(d*m)],[0n,1n,1n],[0n,0n,1n]],A);s=step(s,p,m,k)&L;p=(p+1n)&L}return {s:Number(s),A}});
 let state=Number(t&L),vec=[t,i,1n];while(count){if(count&1n){const a=maps[state];vec=a.A.map(row=>w(row.reduce((z,x,j)=>z+x*vec[j],0n)));state=a.s}count>>=1n;if(count)maps=maps.map(a=>({s:maps[a.s].s,A:mm(maps[a.s].A,a.A)}))}
 return direct(n,vec[1],vec[0],m,k)}

function run(){let seed=0x66f019cc5b142fd3n;function rnd(){seed=w(seed^(seed<<13n));seed^=seed>>7n;seed=w(seed^(seed<<17n));return seed}
let short=0,wide=0,split=0,guard=0;
function eq(a,b){if(!a||!b||a[0]!==b[0]||a[1]!==b[1])throw Error("mismatch "+a+" "+b)}
for(const m of [0n,1n,2n,3n,5n,7n,9n,45n,81n,65536n,H,M,1099511628211n]){
 for(let k=0n;k<32n;k++){let key=(k&L)|(k>=16n?H:0n);for(let j=0;j<12;j++){const i=rnd()&65535n,n=i+BigInt(j*23),t=rnd();eq(candidate(n,i,t,m,key),direct(n,i,t,m,key));short++}
 for(let j=0;j<2;j++){const i=rnd()&65535n,n=M-(rnd()&65535n),t=rnd();const a=candidate(n,i,t,m,key);eq(a,oracle(n,i,t,m,key));wide++;const mid=i+(n-i)/2n,q=candidate(mid,i,t,m,key);eq(candidate(n,q[0],q[1],m,key),a);split++}
 }
}
for(const k of [16n,32n,H|16n,M]){if(candidate(100n,0n,7n,45n,k)!==null)throw Error("guard");guard++}
return {short,wide,split,guard,total:short+wide+split+guard}}
console.log(JSON.stringify(run()));
