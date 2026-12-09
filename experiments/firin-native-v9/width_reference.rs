use std::io::{self,Read,Write};
fn main()->io::Result<()>{let mut b=[0;8];io::stdin().read_exact(&mut b)?;let n=u64::from_le_bytes(b);let mut x=1u32;for _ in 0..n{x=x.wrapping_mul(1664525).wrapping_add(1013904223)}io::stdout().write_all(&(x as u64).to_le_bytes())}
