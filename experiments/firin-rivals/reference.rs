use std::io::{Read, Write};
fn main() -> std::io::Result<()> {
    let mut b=[0u8;8]; std::io::stdin().read_exact(&mut b)?;
    let n=u64::from_le_bytes(b); let mut x=1u64; let mut total=0u64;
    if cfg!(branch) {
        for _ in 0..n {
            x=x.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
            if x < 9223372036854775808 {total=total.wrapping_add(x)} else {total^=x;}
        }
    } else {
        for i in 0..n {x=(x^i).wrapping_mul(6364136223846793005).wrapping_add(1);}
        total=x;
    }
    std::io::stdout().write_all(&total.to_le_bytes())
}
