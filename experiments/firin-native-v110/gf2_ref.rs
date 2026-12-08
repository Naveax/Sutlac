
use std::io::{self,Read,Write};
use std::ffi::{c_long,c_int};
#[repr(C)]struct TS{sec:c_long,nsec:c_long}
extern "C"{fn syscall(n:c_long,...)->c_long;}
fn stamp()->u64{let mut t=TS{sec:0,nsec:0};if unsafe{syscall(228 as c_long,4 as c_int,&mut t as *mut TS)}!=0{std::process::exit(77)}(t.sec as u64).wrapping_mul(1_000_000_000).wrapping_add(t.nsec as u64)}
fn step(mut x:u64)->u64{x^=x<<13;x^=x>>7;x^=x<<17;x}
fn inverse(mut x:u64)->u64{x^=x<<17;x^=x<<34;x^=x>>7;x^=x>>14;x^=x>>28;x^=x>>56;x^=x<<13;x^=x<<26;x^=x<<52;x}
fn jump(mut n:u64,mut x:u64)->u64{
    if n<=256{for _ in 0..n{x=step(x)}return x}
    let back=u64::MAX-n;
    if back<=32{for _ in 0..back{x=inverse(x)}return x}
    let table=if back.count_ones()<n.count_ones(){n=back;&INV}else{&FWD};
    while n!=0{let i=n.trailing_zeros() as usize;let mut y=0;
        while x!=0{y^=table[i][x.trailing_zeros() as usize];x&=x-1;}
        x=y;n&=n-1;
    }x
}
fn read_u()->io::Result<u64>{let mut b=[0;8];io::stdin().read_exact(&mut b)?;Ok(u64::from_le_bytes(b))}
fn main()->io::Result<()>{let n=read_u()?;let i=read_u()?;let x=read_u()?;
#[cfg(not(ordinary))]let begin=stamp();
let y=std::hint::black_box(jump(std::hint::black_box(n).saturating_sub(std::hint::black_box(i)),std::hint::black_box(x)));
#[cfg(ordinary)]return io::stdout().write_all(&y.to_le_bytes());
#[cfg(not(ordinary))]{let elapsed=stamp().wrapping_sub(begin);let mut out=[0u8;16];out[..8].copy_from_slice(&y.to_le_bytes());out[8..].copy_from_slice(&elapsed.to_le_bytes());io::stdout().write_all(&out)}
}
