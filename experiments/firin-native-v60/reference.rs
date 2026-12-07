use std::io::{self,Read,Write};
use std::ffi::{c_long,c_int};
#[repr(C)]
struct Timespec{sec:c_long,nsec:c_long}
extern "C"{fn syscall(n:c_long,...)->c_long;}
fn stamp()->u64{
    let mut ts=Timespec{sec:0,nsec:0};
    if unsafe{syscall(228 as c_long,4 as c_int,&mut ts as *mut Timespec)}!=0{std::process::exit(77);}
    (ts.sec as u64).wrapping_mul(1_000_000_000).wrapping_add(ts.nsec as u64)
}
fn power(mut n:u64)->(u64,u64,u64,u64){
    let(mut a,mut b,mut c,mut d,mut e,mut f,mut l)=(3u64,1u64,0u64,3u64,1u64,0u64,1u64);
    let(mut alpha,mut beta,mut gamma,mut delta,mut r)=(1u64,0u64,0u64,0u64,0u64);
    while n!=0{
        if n&1!=0{
            gamma=gamma.wrapping_add(d.wrapping_mul(alpha));
            delta=delta.wrapping_add(d.wrapping_mul(beta)).wrapping_add(e.wrapping_mul(r)).wrapping_add(f);
            alpha=alpha.wrapping_mul(a);
            beta=a.wrapping_mul(beta).wrapping_add(b.wrapping_mul(r)).wrapping_add(c);
            r=r.wrapping_add(l);
        }
        n>>=1;
        if n!=0{(a,b,c,d,e,f,l)=(a.wrapping_mul(a),b.wrapping_add(a.wrapping_mul(b)),c.wrapping_add(a.wrapping_mul(c)).wrapping_add(b.wrapping_mul(l)),d.wrapping_add(d.wrapping_mul(a)),e.wrapping_add(e).wrapping_add(d.wrapping_mul(b)),f.wrapping_add(f).wrapping_add(d.wrapping_mul(c)).wrapping_add(e.wrapping_mul(l)),l.wrapping_add(l));}
    }
    (alpha,beta,gamma,delta)
}
fn prefix_xor(x:u64)->u64{match x&3{0=>x,1=>1,2=>x.wrapping_add(1),_=>0}}
fn closed_xor(mut a:u64,mut d:u64,n:u64)->u64{
    if n==0{return 0;}
    if d==0{return if n&1!=0{a}else{0};}
    if !d.is_power_of_two(){
        let pos=0u64.wrapping_sub(d);
        if !pos.is_power_of_two(){let mut t=0;for _ in 0..n{t^=a;a=a.wrapping_add(d);}return t;}
        a=a.wrapping_add((n-1).wrapping_mul(d));d=pos;
    }
    let shift=d.trailing_zeros();let q=a>>shift;
    ((prefix_xor(q.wrapping_add(n-1))^prefix_xor(q.wrapping_sub(1)))<<shift)^if n&1!=0{a&(d-1)}else{0}
}
fn recurrence(n:u64,key:u64,m:u64)->u64{
    let(mut t,mut i)=(7u64,0u64);
    if n==0{return t}if m==0{return n-1}
    if m&1==0{let k=m.trailing_zeros() as u64;let cap=(64+k-1)/k;if n>cap{i=n-cap;t=0;}}
    else if n>=128&&(key==0||key==1u64<<63){
        let(mut a,mut b,mut c,mut l,mut count)=(m,1u64,key,1u64,n);
        while count!=0{if count&1!=0{t=a.wrapping_mul(t).wrapping_add(b.wrapping_mul(i)).wrapping_add(c);i=i.wrapping_add(l);}
        count>>=1;if count!=0{c=a.wrapping_mul(c).wrapping_add(b.wrapping_mul(l)).wrapping_add(c);b=a.wrapping_mul(b).wrapping_add(b);a=a.wrapping_mul(a);l=l.wrapping_add(l);}}
        return t
    }
    for j in i..n{t=(t^key).wrapping_mul(m).wrapping_add(j)}t
}
fn hash_cell(mut n:u64,key:u64,mut m:u64)->u64{
    let mut t=7u64;if n==0{return t}if m==0{return 0}if m==1{return t^if n&1!=0{key}else{0}}
    if m&1==0{let k=m.trailing_zeros() as u64;let cap=(64+k-1)/k;if n>cap{n=cap;t=0;}}
    else if n>=128&&(key==0||key==1u64<<63){if n&1!=0{t^=key}while n!=0{if n&1!=0{t=t.wrapping_mul(m)}m=m.wrapping_mul(m);n>>=1;}return t}
    for _ in 0..n{t=(t^key).wrapping_mul(m)}t
}
fn floor_parity(mut n:u64,mut m:u64,mut a:u64,mut b:u64)->u64{
    let mut p=0;loop{if a>=m{p^=((n>>1)&1)&((a/m)&1);a%=m}if b>=m{p^=(n&1)&((b/m)&1);b%=m}
    let y=(a as u128)*(n as u128)+b as u128;if y<m as u128{return p}n=(y/m as u128) as u64;b=(y%m as u128) as u64;std::mem::swap(&mut m,&mut a);}
}
fn general_xor(n:u64,a:u64,d:u64)->u64{
    let mut t=0;if n<1048576{for i in 0..n{t^=a.wrapping_add(i.wrapping_mul(d))}return t}
    for j in 0..64{let bit=1u64<<j;if floor_parity(n,bit,d,a)!=0{t|=bit}}t
}
#[inline(never)]
fn kernel(case:u64,n:u64,mut a:u64,mut b:u64,mut c:u64,d:u64,e:u64,f:u64,g:u64)->u64{
    let mut t=0u64;
    match case{
        0|1=>{
            let(alpha,beta,gamma,delta)=power(n);
            let s=(3u64*4096*4095/2).wrapping_add(4096u64.wrapping_mul(n));
            t=gamma.wrapping_mul(s).wrapping_add(4096u64.wrapping_mul(delta));
            if case==1{for i in 0u64..4096{t=(t^alpha.wrapping_mul(i.wrapping_mul(3).wrapping_add(n)).wrapping_add(beta)).wrapping_mul(1099511628211);}}
        }
        2=>{for _ in 0..n{t=t.wrapping_add(a);t^=b;a=a.wrapping_add(b);b=a.wrapping_sub(b);}}
        3=>{for i in 0..n{t=(t^(((123u64*7+456)%997)*3+5)).wrapping_mul(3).wrapping_add(i);}}
        4=>{for i in 0..n{t=(t^((13u64*19+17)*(13+19+11))).wrapping_mul(3).wrapping_add(i);}}
        6=>{let k=a.wrapping_mul(b);for i in 0..n{t=(t^k).wrapping_mul(3).wrapping_add(i);}}
        7=>{for _ in 0..n{let k=a.wrapping_mul(b);t=k.wrapping_add(k^t);a=a.wrapping_add(1);}}
        8=>{for _ in 0..n{t^=a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d));a=a.wrapping_add(1);c=c.wrapping_add(1);}}
        9|10=>{t=recurrence(n,a,if case==9{45}else{81});}
        11=>{t=if n==0{7}else{n-1};}
        12=>{t=recurrence(n,a,1);}
        13=>{t=recurrence(n,a,2);}
        14=>{t=recurrence(n,a,4);}
        15=>{t=recurrence(n,a,8);}
        16=>{t=closed_xor(a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d),n);}
        17=>{t=closed_xor(a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d),n);}
        18=>{t=closed_xor(a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d),n);}
        19=>{t=closed_xor(a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d),n);}
        20=>{t=closed_xor(a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d),n);}
        21=>{t=recurrence(n,a,7);}
        22=>{t=recurrence(n,a,11);}
        23=>{t=recurrence(n,a,13);}
        24=>{t=recurrence(n,a,17);}
        25=>{t=recurrence(n,a,19);}
        26=>{t=recurrence(n,a,21);}
        27=>{t=recurrence(n,a,37);}
        28=>{t=recurrence(n,a,41);}
        29=>{t=recurrence(n,a,73);}
        30=>{t=a;for _ in 0..n{t=t.wrapping_add(b);t^=c;t=t.wrapping_mul(d);}}
        31=>{t=a;for _ in 0..n{t=t.wrapping_add(b);t^=c;t=t.wrapping_mul(d);t=t.wrapping_sub(e);t=t.wrapping_add(f);t^=g;}}
        32=>{t=a;for _ in 0..n{t=t.wrapping_add(b);t^=c;t=t.wrapping_mul(d);t=t.wrapping_sub(e);t=t.wrapping_add(f);t^=g;t=t.wrapping_add(b);t^=c;t=t.wrapping_mul(d);t=t.wrapping_sub(e);t=t.wrapping_add(f);t^=g;}}
        33=>{t=7;for _ in 0..n{t=t.wrapping_add(b);t^=b;}}
        34=>{t=7;for _ in 0..n{t=t.wrapping_add(b);t^=b;t=t.wrapping_mul(b);t=t.wrapping_sub(b);}}
        35=>{t=7;for _ in 0..n{t=t.wrapping_add(b);t^=b;t=t.wrapping_mul(b);t=t.wrapping_sub(b);t=t.wrapping_add(b);t^=b;t=t.wrapping_mul(b);t=t.wrapping_sub(b);}}
        36=>{t=recurrence(n,a,6);}
        37=>{t=recurrence(n,a,10);}
        38=>{t=recurrence(n,a,12);}
        39=>{t=recurrence(n,a,16);}
        40=>{t=recurrence(n,a,24);}
        41=>{t=recurrence(n,a,256);}
        42=>{t=recurrence(n,a,65536);}
        43=>{t=recurrence(n,a,4294967296);}
        44=>{t=recurrence(n,a,9223372036854775808);}
        45=>{t=recurrence(n,a,18446744073709551614);}
        46=>{t=recurrence(n,a,1);}
        47=>{t=recurrence(n,a,3);}
        48=>{t=recurrence(n,a,7);}
        49=>{t=recurrence(n,a,45);}
        50=>{t=recurrence(n,a,81);}
        51=>{t=recurrence(n,a,45);}
        52=>{t=hash_cell(n,b,1099511628211);}
        53=>{t=hash_cell(n,b,1099511628211);}
        54=>{t=hash_cell(n,b,1099511628211);}
        55=>{t=hash_cell(n,b,45);}
        56=>{t=hash_cell(n,b,45);}
        57=>{t=hash_cell(n,b,1);}
        58=>{t=hash_cell(n,b,6);}
        59=>{t=hash_cell(n,b,24);}
        60=>{t=hash_cell(n,b,0);}
        61=>{t=general_xor(n,a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d));}
        62=>{t=general_xor(n,a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d));}
        63=>{t=general_xor(n,a.wrapping_mul(b).wrapping_add(c.wrapping_mul(d)),b.wrapping_add(d));}
        _=>t=n,
    }
    t
}
fn read_u()->io::Result<u64>{let mut b=[0u8;8];io::stdin().read_exact(&mut b)?;Ok(u64::from_le_bytes(b))}
fn main()->io::Result<()>{
    let case:u64=env!("CASE").parse().unwrap();
    const ARGS:[usize;64]=[0,0,2,0,0,0,2,2,4,1,1,1,1,1,1,1,4,4,4,4,4,1,1,1,1,1,1,1,1,1,7,7,7,2,2,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,4,4,4];
    let mut words=[0u64;8];for i in 0..=ARGS[case as usize]{words[i]=read_u()?;}
    let [n,a,b,c,d,e,f,g]=words;
    #[cfg(not(ordinary))] let start=stamp();
    let result=std::hint::black_box(kernel(case,std::hint::black_box(n),std::hint::black_box(a),std::hint::black_box(b),std::hint::black_box(c),std::hint::black_box(d),std::hint::black_box(e),std::hint::black_box(f),std::hint::black_box(g)));
    #[cfg(ordinary)] return io::stdout().write_all(&result.to_le_bytes());
    #[cfg(not(ordinary))] {
    let elapsed=stamp().wrapping_sub(start);
    let mut out=[0u8;16];out[..8].copy_from_slice(&result.to_le_bytes());out[8..].copy_from_slice(&elapsed.to_le_bytes());io::stdout().write_all(&out)
    }
}
