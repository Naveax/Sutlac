use std::io::{self,Read,Write};
fn main()->io::Result<()>{let mut b=[0;8];io::stdin().read_exact(&mut b)?;let n=u64::from_le_bytes(b);let mut x=1u64;
#[cfg(closed)] {if n!=0{x=x.wrapping_add((n>>1).wrapping_mul((n-1)|1).wrapping_mul(7)).wrapping_add(n.wrapping_mul(3));}}
#[cfg(not(closed))] {for i in 0..n{x=x.wrapping_add(i.wrapping_mul(7).wrapping_add(3));}}
io::stdout().write_all(&x.to_le_bytes())}
