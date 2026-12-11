use std::io::{self,Read,Write};
#[cfg(closed)]
type Mat=[[u64;4];4];
#[cfg(closed)]
fn product(a:Mat,b:Mat)->Mat{
    let mut r=[[0u64;4];4];
    for i in 0..4 {for j in 0..4{for k in 0..4{r[i][j]=r[i][j].wrapping_add(a[i][k].wrapping_mul(b[k][j]));}}}r
}
#[cfg(closed)]
fn power(mut n:u64)->Mat{
    let mut m=[[3,1,0,0],[0,1,0,1],[3,1,1,0],[0,0,0,1]];
    let mut r=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
    while n!=0{if n&1!=0{r=product(r,m);}n>>=1;if n!=0{m=product(m,m);}}r
}
fn main()->io::Result<()>{
    let mut b=[0;8];io::stdin().read_exact(&mut b)?;let rounds=u64::from_le_bytes(b);
    let mut a=[0u64;4096];let mut total=0u64;
    for(i,v)in a.iter_mut().enumerate(){*v=(i as u64).wrapping_mul(3).wrapping_add(rounds);}
    #[cfg(closed)] {let m=power(rounds);for v in a.iter_mut(){let old=*v;total=total.wrapping_add(m[2][0].wrapping_mul(old).wrapping_add(m[2][3]));*v=m[0][0].wrapping_mul(old).wrapping_add(m[0][3]);}}
    #[cfg(not(closed))] {for r in 0..rounds{for v in a.iter_mut(){*v=v.wrapping_mul(3).wrapping_add(r);total=total.wrapping_add(*v);}}}
    #[cfg(state)] {for v in a{total=(total^v).wrapping_mul(1099511628211);}}
    io::stdout().write_all(&total.to_le_bytes())
}
