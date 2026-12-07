use std::io::{self,Read,Write};
type Mat=[[u64;4];4];
fn product(a:Mat,b:Mat)->Mat{
    let mut r=[[0u64;4];4];
    for i in 0..4 {for j in 0..4{for k in 0..4{r[i][j]=r[i][j].wrapping_add(a[i][k].wrapping_mul(b[k][j]));}}}r
}
fn power(mut n:u64)->Mat{
    let mut m=[[3,1,0,0],[0,1,0,1],[3,1,1,0],[0,0,0,1]];
    let mut r=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
    while n!=0{if n&1!=0{r=product(r,m);}n>>=1;if n!=0{m=product(m,m);}}r
}
fn main()->io::Result<()>{
    let mut b=[0;8];io::stdin().read_exact(&mut b)?;let rounds=u64::from_le_bytes(b);
    let m=power(rounds);
    let initial=(3u64*4096*4095/2).wrapping_add(4096u64.wrapping_mul(rounds));
    let total=m[2][0].wrapping_mul(initial).wrapping_add(4096u64.wrapping_mul(m[2][3]));
    io::stdout().write_all(&total.to_le_bytes())
}
