use std::io::{self,Read,Write};
fn main()->io::Result<()>{let mut b=[0;8];io::stdin().read_exact(&mut b)?;let rounds=u64::from_le_bytes(b);let mut a=[0u64;4096];let mut total=0u64;
for(i,v)in a.iter_mut().enumerate(){*v=(i as u64).wrapping_mul(3).wrapping_add(rounds);}
for r in 0..rounds{for v in a.iter_mut(){*v=v.wrapping_mul(3).wrapping_add(r);total=total.wrapping_add(*v);}}
io::stdout().write_all(&total.to_le_bytes())}
