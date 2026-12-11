use std::io::{self,Read,Write};
fn below(a:u64,b:u64)->bool{a<b}
fn main()->io::Result<()>{let mut b=[0;8];io::stdin().read_exact(&mut b)?;let n=u64::from_le_bytes(b);let mut x=1u64;let mut t=0u64;for _ in 0..n{x=x.wrapping_mul(2862933555777941757).wrapping_add(3037000493);if below(x,1<<63){t=t.wrapping_add(x)}else{t^=x}}io::stdout().write_all(&t.to_le_bytes())}
