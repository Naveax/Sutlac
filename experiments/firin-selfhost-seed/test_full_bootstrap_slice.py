"""Bounded compiler bootstrap: all three native components, not only lexer.

Stage0 builds Stage1. Stage1 builds all Stage2 components. Stage2 alone
builds all Stage3 components. Stage2/3 bytes and independent program
outputs must agree. This is the admitted bootstrap grammar, not the
complete historical FIRIN language or frozen rival performance gate.
"""
import hashlib
import pathlib
import random
import re
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
NAMES=("lexer_bootstrap","parse_bootstrap_module","emit_bootstrap_module")
PUNCT=b"!()*+,-%<=[]^\n"
TOKEN=re.compile(rb"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[ \t\r]+|["+re.escape(PUNCT)+rb"]")
def lex_oracle(data):
    ids={};words=[];pos=0
    while pos<len(data):
        m=TOKEN.match(data,pos);assert m is not None
        tok=m.group()
        if tok[0] in b" \t\r":pass
        elif tok[0] in b"0123456789":
            assert m.end()==len(data) or not re.match(rb"[A-Za-z_]",data[m.end():])
            number=int(tok.lstrip(b"0") or b"0");assert number<=MAX
            words.extend((2,pos,len(tok),number))
        elif tok[0] in PUNCT:words.extend((3,pos,1,tok[0]))
        else:
            assert len(tok)<=16
            value=int.from_bytes(tok,"big") if len(tok)<=8 else (1<<63)+ids.setdefault(tok,len(ids))
            words.extend((1,pos,len(tok),value))
        pos=m.end()
    return pack(*words,0,len(data),0,0)
def framed(sizes,funcs,main):
    out=[len(sizes),*sizes,len(funcs)]
    for argc,body in funcs+[(0,main)]:
        out.extend((argc,len(body)))
        out.extend(x for pair in body for x in pair)
    return pack(*out)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xB1319)
    data={name:(ROOT/(name+".stc")).read_bytes() for name in NAMES}
    for name,src in data.items():
        assert len(src)<=16384,name
        assert len(lex_oracle(src))//32<=8192,name
    good=[
        ("exit 0\n",[],(0,b"")),
        ("let abcdefgh=2\nlet abcdefghi=3\nlet abcdefghj=5\nlet abcdefghijklmno1=7\nlet abcdefghijklmno2=11\nwrite64 abcdefgh+abcdefghi*abcdefghj+abcdefghijklmno1*abcdefghijklmno2\nexit 0\n",[],(0,pack(94))),
        ("fn verylongfunction(a)\nlet longlocalname=a%7\nreturn longlocalname\nend\nwrite64 verylongfunction(100)\nexit 0\n",[],(0,pack(2))),
        ("array verylongarray[8192]\nset verylongarray[8191]=18446744073709551615\nwrite64 verylongarray[8191]\nwrite64 verylongarray[0]\nexit 0\n",[],(0,pack(MAX,0))),
        ("write64 17\nwrite64 1%0\nexit 0\n",[],(75,pack(17))),
        ("write64 2+11%4*3\nwrite64 20%6%3\nexit 0\n",[],(0,pack(11,2))),
        ("write64 shl64(shr64(input64,8),4)\nexit 0\n",[MAX],(0,pack((MAX>>8)<<4))),
        ("write64 shl64(1+2,63)\nwrite64 shr64(18446744073709551615,0)\nexit 0\n",[],(0,pack(1<<63,MAX))),
        ("array a[8192]\nwrite64 a[8192]\nexit 0\n",[],(76,b"")),
        (" "*12000+"write64 17\nexit 0\n",[],(0,pack(17))),
        (" "*16377+"exit 0\n",[],(0,b"")),
        ("\n"*8190+"exit 0\n",[],None), # over token budget, tested separately below
    ]
    good.pop()
    # Native shift, modulo, unsigned high-bit boundaries and nested array/loop expressions.
    for _ in range(90):
        a=rng.getrandbits(64);b=rng.getrandbits(64) or 1;k=rng.randrange(64)
        want=(a%b,((a<<k)&MAX),a>>k)
        s=f"let longvalue=input64\nlet divisor=input64\nwrite64 longvalue%divisor\nwrite64 shl64(longvalue,{k})\nwrite64 shr64(longvalue,{k})\nexit 0\n"
        good.append((s,[a,b],(0,pack(*want))))
    bad=[
        "let abcdefghijklmnopq=1\nexit 0\n",
        "let abcdefghi=1\nlet abcdefghi=2\nexit 0\n",
        "let abcdefghi=1\nwrite64 abcdefghj\nexit 0\n",
        "array abcdefghi[2]\nlet abcdefghi=0\nexit 0\n",
        "array a[8193]\nexit 0\n",
        "write64 shr64(1,64)\nexit 0\n",
        "write64 shr64(1,input64)\nexit 0\n",
        "write64 shl64(1,1+2)\nexit 0\n",
        "write64 shr64(1)\nexit 0\n",
        "write64 shl64(,1)\nexit 0\n",
        "write64 shr64(1,1,2)\nexit 0\n",
        "fn f(a)\nreturn shr64(a,1)\nend\nexit 0\n",
        "let shr64=1\nexit 0\n",
        "write64 1%\nexit 0\n",
        " "*16378+"exit 0\n",
        "\n"*8190+"exit 0\n",
    ]
    malformed=[
        framed([],[],[(1,1),(24,0),(9,0),(1,0),(10,0)]),
        framed([],[],[(1,1),(1,2),(24,1),(9,0),(1,0),(10,0)]),
        framed([],[],[(1,1),(25,64),(9,0),(1,0),(10,0)]),
        framed([],[],[(26,0),(9,0),(1,0),(10,0)]),
        framed([],[(0,[(1,1),(25,1),(18,0)])],[(1,0),(10,0)]),
        framed([8193],[],[(1,0),(10,0)]),
    ]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            paths={i:[t/(name+str(i)+mode) for name in NAMES] for i in (1,2,3)}
            for name,out in zip(NAMES,paths[1]):
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,mode],check=True,timeout=180)
            def compile_source(stage,src):
                lexer,parser,emitter=paths[stage]
                st,tokens=run(lexer,pack(len(src),*src))
                if st:return st,b""
                st,ir=run(parser,tokens)
                if st:return st,b""
                return run(emitter,ir)
            for i in (2,3):
                for name,out in zip(NAMES,paths[i]):
                    st,elf=compile_source(i-1,data[name]);assert st==0 and elf[:4]==b"\x7fELF",(mode,i,name,st)
                    assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                    out.write_bytes(elf);out.chmod(0o700)
                    print("BOOTSTRAP_COMPONENT",mode,i,name,len(elf),hashlib.sha256(elf).hexdigest(),flush=True)
            for a,b in zip(paths[2],paths[3]):assert a.read_bytes()==b.read_bytes(),(mode,a.name)
            native=t/("native"+mode);cases=rejects=0
            for s,values,want in good:
                raw=s.encode();payload=pack(len(raw),*raw)
                for i in (1,2,3):assert run(paths[i][0],payload)==(0,lex_oracle(raw)),(mode,i,s[:100])
                st,elf=compile_source(1,raw);assert st==0,(mode,s[:100],st)
                for i in (2,3):assert compile_source(i,raw)==(0,elf),(mode,i,s[:100])
                native.write_bytes(elf);native.chmod(0o700)
                assert run(native,pack(*values))==want,(mode,s[:100],want)
                cases+=1
            for s in bad:
                for i in (1,2,3):assert compile_source(i,s.encode())==(65,b""),(mode,i,s[:100])
                rejects+=1
            for raw in malformed:
                for i in (1,2,3):assert run(paths[i][2],raw)==(65,b""),(mode,i,raw[:80])
                rejects+=1
            for raw in (b"",pack(1,8192),pack(0,0,0,1,10)):
                for i in (1,2,3):assert run(paths[i][2],raw)==(74,b"")
                rejects+=1
            print("FULL_BOOTSTRAP_SLICE",mode,"3 components Stage2/3 byte-identical",cases,"oracle programs",rejects,"rejects PASS",flush=True)
    print("FULL_LANGUAGE_SELFHOST NOT_RUN; PRODUCTION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
