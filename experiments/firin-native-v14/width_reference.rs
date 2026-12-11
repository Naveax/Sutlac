use std::io::{self,Read,Write};
fn main()->io::Result<()>{let mut b0=[0;8];io::stdin().read_exact(&mut b0)?;let n=u64::from_le_bytes(b0);let mut x=1u32;
#[cfg(closed)] {let(mut a,mut b,mut k)=(1664525u32,1013904223u32,n);while k!=0{if k&1!=0{x=a.wrapping_mul(x).wrapping_add(b);}b=a.wrapping_mul(b).wrapping_add(b);a=a.wrapping_mul(a);k>>=1;}}
#[cfg(not(closed))] {for _ in 0..n{x=x.wrapping_mul(1664525).wrapping_add(1013904223);}}
io::stdout().write_all(&(x as u64).to_le_bytes())}
