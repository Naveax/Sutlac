// Independent reference for admitted ASCII long-identifier streams only.
use std::io::{Read,Write};
fn main(){
    let code=run();
    std::process::exit(code);
}
fn run()->i32{
    let mut input=Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() || input.len()<8{return 74;}
    let n=u64::from_le_bytes(input[..8].try_into().unwrap());
    if n>65536{return 65;}let n=n as usize;
    let bytes=(n+7)&!7;
    if input.len()<8+bytes{return 74;}
    let data=&input[8..8+bytes];
    if data[n..].iter().any(|&v|v!=0){return 65;}
    let mut keys=[(0u64,0u64);2048];let mut slots=[0usize;4096];
    let mut nn=0usize;let mut p=0usize;let mut out=Vec::with_capacity(4*(8192+1)*8);
    let mut status=0;
    while p<n{
        if data[p]==b' '{p+=1;continue;}
        let s=p;let(mut a,mut b)=(0u64,0u64);
        while p<n&&data[p]!=b' '{
            let x=data[p];let j=p-s;
            if j>=16||!(x.is_ascii_alphabetic()||x==b'_'||(j!=0&&x.is_ascii_digit())){return 65;}
            if j<8{a=a*256+x as u64;}else{b=b*256+x as u64;}p+=1;
        }
        if p-s<=8{return 65;}
        let mut j=(a.wrapping_mul(11400714819323198485).wrapping_add(b.wrapping_mul(14029467366897019727))>>52)as usize;
        let mut id=slots[j];
        while id!=0&&keys[id-1]!=(a,b){j=(j+1)&4095;id=slots[j];}
        if id==0{
            if nn==2048{status=65;break;}
            keys[nn]=(a,b);nn+=1;id=nn;slots[j]=id;
        }
        for w in [1u64,s as u64,(p-s)as u64,(1u64<<63)+(id-1)as u64]{out.extend_from_slice(&w.to_le_bytes());}
    }
    if status==0{for w in [0u64,n as u64,0,0]{out.extend_from_slice(&w.to_le_bytes());}}
    if std::io::stdout().write_all(&out).is_err(){return 74;}status
}
