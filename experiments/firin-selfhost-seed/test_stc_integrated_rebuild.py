"""Exact optimized STC lexer/parser/emitter rebuild, no Stage0 after seed.
Three native executables; Python only drives the independent validation.
Not a full historical-language, standalone-driver or production claim."""
import hashlib,json,pathlib,random,struct,subprocess,sys,tempfile
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_hash_intern import frame
from test_full_bootstrap_slice import lex_oracle
ROOT=pathlib.Path(__file__).parent
SOURCES={"lexer":"lexer_bootstrap_class_block.stc","parser":"parse_bootstrap_module.stc","emitter":"emit_bootstrap_mem_cmp_io.stc"}
def put(p,b):
    assert b[:4]==b"\x7fELF" and struct.unpack_from("<QQ",b,96)==(len(b),len(b))
    p.write_bytes(b);p.chmod(0o700)
def digest(b):return hashlib.sha256(b).hexdigest()
def compile_stc(components,raw):
    st,tok=run(components/"lexer",frame(raw));assert st==0,("lexer",st,len(raw))
    assert tok==lex_oracle(raw)
    st,ir=run(components/"parser",tok);assert st==0,("parser",st,len(raw))
    st,elf=run(components/"emitter",ir);assert st==0,("emitter",st,len(raw))
    return elf
def main():
    bundle,emitter=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:3])
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    rng=random.Random(0xB1280)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);seed=t/"seed";seed.mkdir()
        sources={k:(ROOT/p).read_bytes() for k,p in SOURCES.items()}
        # Construct optimized seed using only pinned STC-built components.
        for name,raw in sources.items():
            st,tok=run(bundle/"lexer_bootstrap",pack(len(raw),*raw));assert st==0
            assert tok==lex_oracle(raw)
            st,ir=run(bundle/"parse_bootstrap_module",tok);assert st==0
            st,elf=run(emitter,ir);assert st==0
            put(seed/name,elf)
        assert (seed/"emitter").read_bytes()==emitter.read_bytes()
        expected={k:(seed/k).read_bytes() for k in sources}
        print("STC_INTEGRATED_SEED",json.dumps({k:{"source":SOURCES[k],"source_sha256":digest(sources[k]),"elf_sha256":digest(b),"bytes":len(b)} for k,b in expected.items()},sort_keys=True),flush=True)
        # From here use only current native STC components. Delete each prior
        # private generation after its successor is verified.
        active=seed
        for gen in (2,3,4):
            nxt=t/f"generation-{gen}";nxt.mkdir()
            for name,raw in sources.items():
                elf=compile_stc(active,raw)
                assert elf==expected[name],(gen,name,digest(elf),digest(expected[name]))
                put(nxt/name,elf)
            for p in active.iterdir():p.unlink()
            active.rmdir();active=nxt
            print("STC_INTEGRATED_GENERATION",gen,"3/3 byte-identical; prior generation removed",flush=True)
        fixtures=[
            (b"exit 0\n",[],(0,b"")),
            (b"let a=input64\nlet b=input64\nwrite64 a+b\nexit 0\n",[MAX,1],(0,pack(0))),
            (b"array arr[8192]\nset arr[8191]=input64\nwrite64 arr[8191]\nexit 0\n",[MAX],(0,pack(MAX))),
            (b"write64 9\nwrite64 1%0\nexit 0\n",[],(75,pack(9))),
            (b"fn f(x)\nreturn x*17+3\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n",[MAX],(0,pack((MAX*17+3)&MAX))),
            (b" "*16377+b"exit 0\n",[],(0,b"")),
        ]
        for _ in range(64):
            x,y=rng.getrandbits(64),rng.getrandbits(64);n=rng.randrange(0,257);v=x
            for i in range(n):v=((v*17)+y+i)&MAX
            raw=b"let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nwhile i<n\nset a=((a*17)+b)+i\nset i=i+1\nend\nwrite64 a\nexit 0\n"
            fixtures.append((raw,[n,x,y],(0,pack(v))))
        output=t/"program"
        for raw,values,want in fixtures:
            put(output,compile_stc(active,raw))
            assert run(output,pack(*values))==want
        # Lexer and parser rejection: no ELF output should be published.
        rejects=0
        for raw in (b"\xff",b"let abcdefghijklmnopq=1\nexit 0\n",b"exit missing\n",b"let x=1\n",b""):
            st,tok=run(active/"lexer",frame(raw))
            if st==0:
                st,ir=run(active/"parser",tok)
                if st==0:st,_=run(active/"emitter",ir)
            assert st!=0,(raw,st)
            rejects+=1
        print("STC_INTEGRATED_ACCEPT",json.dumps({"native_components":3,"byte_identical_rebuilds":9,"program_oracle_cases":len(fixtures),"rejects":rejects,"stage0_invocations_after_seed":0,"source_limit":16384,"scope":"bounded Linux x86-64 native bootstrap","full_language":False,"standalone_driver":False}),flush=True)
if __name__=="__main__":main()
