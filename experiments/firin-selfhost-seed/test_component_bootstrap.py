"""Actual component bootstrap, not full compiler self-hosting.

Stage0 builds lexer/parser/emitter. The SUTLAC pipeline compiles its
lexer source to a new native lexer. That lexer reproduces the same
lexer bytes using the same parser/emitter, and compiles other
supported components. The parser/emitter are NOT rebuilt here.
"""
import hashlib
import pathlib
import random
import re
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
PUNCT=b"!()*+,-%<=[]^\n"
TOKEN=re.compile(rb"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[ \t\r]+|["+re.escape(PUNCT)+rb"]")
def expected_lex(data):
    words=[];pos=0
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
            assert len(tok)<=8
            words.extend((1,pos,len(tok),int.from_bytes(tok,"big")))
        pos=m.end()
    return pack(*words,0,len(data),0,0)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xB1301)
    samples=[b"",b"exit 0\n",b"let abcdefg1=42\n",b"let abcdefg2=0\n",
             b"fn f(a,b)\nreturn a+b\nend\n",b"0"*4096,b" "*4096,
             b"18446744073709551615\n",PUNCT,b"\t\r\n"]
    atoms=[b"x",b"_abc123",b"fn",b"let",b"0",b"9999",b"18446744073709551615",
           b"+",b"*",b"\n",b"[",b"]",b"(",b")",b"!="]
    samples += [b" ".join(rng.choice(atoms) for _ in range(rng.randrange(1,60))) for _ in range(100)]
    invalid=[b"abcdefghi",b"18446744073709551616",b"12a",b"\x00",b"\xff",b" "*4097]
    ranges=[(0,0,0),(MAX,1,MAX),(MAX,0,MAX),(0,MAX,MAX),(MAX,MAX,0)]
    ranges += [(rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(100)]
    symbols=[(b"a",[b"a"]),(b"a",[b"b"]),(b"abcdefg1",[b"abcdefg2",b"abcdefg1"]),(b"x",[b"x",b"x"])]
    for _ in range(80):
        key=bytes(rng.randrange(97,123) for _ in range(rng.randrange(1,9)))
        keys=[bytes(rng.randrange(97,123) for _ in range(rng.randrange(1,9))) for _ in range(rng.randrange(0,12))]
        if rng.randrange(2):keys.insert(rng.randrange(len(keys)+1),key)
        symbols.append((key,keys))
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lex,parse,emit=[t/(x+mode) for x in ("lex0","parse0","emit0")]
            for name,out in [("lexer_program",lex),("parse_array_module",parse),("emit_array_module",emit)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,mode],check=True,timeout=120)
            def build(lexer,name,out):
                raw=(ROOT/(name+".stc")).read_bytes()
                assert len(raw)<=4096
                st,tokens=run(lexer,pack(len(raw),*raw));assert st==0,(name,st)
                st,ir=run(parse,tokens);assert st==0,(name,st)
                st,elf=run(emit,ir);assert st==0 and elf[:4]==b"\x7fELF",(name,st)
                out.write_bytes(elf);out.chmod(0o700)
                return elf
            lex1,lex2=t/"lex1",t/"lex2"
            elf1=build(lex,"lexer_program",lex1)
            elf2=build(lex1,"lexer_program",lex2)
            assert elf1==elf2
            cases=0
            for data in samples:
                raw=pack(len(data),*data);want=(0,expected_lex(data))
                assert run(lex,raw)==run(lex1,raw)==run(lex2,raw)==want
                cases+=1
            for data in invalid:
                raw=pack(len(data),*data)
                a=run(lex,raw);assert a[0]==65 and run(lex1,raw)==run(lex2,raw)==a
            for raw in [b"",pack(2,65),pack(1,256)]:
                a=run(lex,raw);assert a[0] in (65,74) and run(lex1,raw)==run(lex2,raw)==a
            for name in ("checked_range","symbol_lookup","parse_exit_tokens"):
                a,b,baseline=[t/(name+str(i)+mode) for i in (1,2,0)]
                assert build(lex1,name,a)==build(lex2,name,b)
                subprocess.run([cc,ROOT/(name+".stc"),"-o",baseline,mode],check=True,timeout=120)
                def check(raw,want):
                    assert run(baseline,raw)==run(a,raw)==run(b,raw)==want,(name,raw[:80])
                if name=="checked_range":
                    for off,length,cap in ranges:
                        check(pack(off,length,cap),(0,pack(int(off<=cap and length<=cap-off))))
                        cases+=1
                elif name=="symbol_lookup":
                    for key,keys in symbols:
                        ids=[i for i,k in enumerate(keys) if k==key]
                        raw=pack(len(keys),len(key),*key,*(x for k in keys for x in (len(k),*k)))
                        check(raw,(65,b"") if len(ids)>1 else (0,pack(ids[0] if ids else MAX)))
                        cases+=1
                else:
                    for value in [0,1,255,256,MAX]+[rng.getrandbits(64) for _ in range(40)]:
                        check(pack(1,0,4,1702390132,2,5,len(str(value)),value,0,5+len(str(value)),0,0),(0,pack(value)))
                        cases+=1
                    check(pack(1,0,4,0),(65,b""))
            print("COMPONENT_BOOTSTRAP",mode,"lexer repeat byte-identical",len(elf1),
                  hashlib.sha256(elf1).hexdigest(),cases,"oracle cases",len(invalid)+3,"lexer rejects PASS",flush=True)
    print("PARSER_REBUILD NOT_RUN; EMITTER_REBUILD NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()
