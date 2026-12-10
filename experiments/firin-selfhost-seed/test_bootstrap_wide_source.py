"""64 KiB opt-in source framing, unchanged IR/token bounds."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
CAP=65536
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    rng=random.Random(0xB1254)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);oldlex=bundle/"lexer_bootstrap";oldparse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        paths=[]
        for name in ("lexer_bootstrap_wide_source","parse_bootstrap_wide_source"):
            src=ROOT/(name+".stc");exe=t/name;seed=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,exe],check=True,timeout=65)
            subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
            paths.append((src,exe,seed))
        _,lex,_=paths[0];_,parse,_=paths[1]
        def tokens(e,s):
            st,tok=run(e,pack(len(s),*s));assert st==0,(st,len(s));return tok
        def ir(e,tok):
            st,d=run(e,tok);assert st==0,(st,len(tok));return d
        def elf(d):
            st,b=run(emit,d);assert st==0 and b[:4]==b"\x7fELF"
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):p.write_bytes(b);p.chmod(0o700)
        for src,exe,seed in paths:
            data=src.read_bytes()
            a=tokens(oldlex,data);b=tokens(lex,data);assert a==b==tokens(lex,data)
            d=ir(oldparse,a);assert d==ir(parse,b)
            binary=elf(d);assert exe.read_bytes()==binary
            # Compile with new stages; execute newly produced stages for a second round.
            rebuilt=t/(exe.name+"_rebuilt");put(rebuilt,binary)
            if exe==lex:
                assert tokens(rebuilt,data)==a==tokens(seed,data)
            else:
                assert ir(rebuilt,a)==d==ir(seed,a)
            print("WIDE_SOURCE_BOOTSTRAP",exe.name,len(binary),hashlib.sha256(binary).hexdigest(),"PASS",flush=True)
        for _ in range(128):
            x=rng.getrandbits(64);y=rng.getrandbits(64)
            data=f"let x={x}\nlet y={y}\nwrite64 x+y\nexit 0\n".encode()
            tok=tokens(oldlex,data)
            assert tok==tokens(lex,data)
            assert ir(oldparse,tok)==ir(parse,tok)
            assert tokens(paths[0][2],data)==tok and ir(paths[1][2],tok)==ir(parse,tok)
        print("WIDE_SOURCE_LEGACY",128,"PASS",flush=True)
        small=b"let x=input64\nwrite64 x+1\nexit 0\n";tok=tokens(oldlex,small);d=ir(oldparse,tok)
        words=list(struct.unpack("<"+"Q"*(len(tok)//8),tok))
        exe=t/"program";put(exe,elf(d))
        for n in (16383,16384,16385,32768,65535,65536):
            for left in (True,False):
                delta=n-len(small);data=(b" "*delta+small) if left else (small+b" "*delta)
                expect=words[:]
                if left:
                    for j in range(1,len(expect),4):expect[j]+=delta
                else:expect[-3]+=delta
                actual=tokens(lex,data);assert actual==pack(*expect)
                assert tokens(paths[0][2],data)==actual
                assert ir(parse,actual)==d==ir(paths[1][2],actual)
                if n>16384:
                    assert run(oldlex,pack(len(data),*data))==(65,b"")
                    assert run(oldparse,actual)==(65,b"")
                else:assert tokens(oldlex,data)==actual and ir(oldparse,actual)==d
                assert run(exe,pack(MAX))==(0,pack(0))
        print("WIDE_SOURCE_POSITION",12,"PASS",flush=True)
        # Real non-padding expansion; all token/IR limits remain in force.
        for count in (600,700,900):
            data=b"let x=input64\n"+b"set x=x+18446744073709551615\n"*count+b"write64 x\nexit 0\n"
            assert 16384<len(data)<=CAP
            tok=tokens(lex,data);assert len(tok)//32<8192
            d=ir(parse,tok);assert ir(paths[1][2],tok)==d
            put(exe,elf(d))
            for x in (0,1,MAX,rng.getrandbits(64)):
                assert run(exe,pack(x))==(0,pack((x-count)&MAX))
        print("WIDE_SOURCE_NATIVE",12,"PASS",flush=True)
        # Malformed length, truncated framing, invalid bytes, forged coordinates.
        for payload,status in [(pack(CAP+1),65),(pack(MAX),65),(pack(CAP,32),74),(pack(1,256),65),
                               (pack(3,65,0,10),65),(pack(1,255),65)]:
            assert run(lex,payload)[0]==status
            assert run(paths[0][2],payload)[0]==status
        bad=[pack(1,CAP+1,1,1),pack(1,CAP-1,2,1),pack(1,CAP,MAX,1),pack(1,MAX,1,1)]
        valid=tokens(lex,small)
        bad.append(valid[:-24]+pack(CAP+1,0,0))
        bad.append(pack(3,1,1,10,3,0,1,10))
        # 8192 newline tokens consume the parser's record budget without EOF.
        crowded=tokens(lex,b"\n"*8192+small)
        bad.append(crowded)
        for data in bad:
            assert run(parse,data)==(65,b"")
            assert run(paths[1][2],data)==(65,b"")
        print("WIDE_SOURCE_REJECT",13,"PASS",flush=True)
        # Same input, old and new lexer wall time diagnostic; no speed claim.
        data=b" "*16000+small;payload=pack(len(data),*data);want=tokens(oldlex,data)
        timings={"old":[],"wide":[]};exe_by_name={"old":oldlex,"wide":lex}
        for _ in range(31):
            order=list(timings);rng.shuffle(order)
            for name in order:
                start=time.perf_counter_ns();actual=run(exe_by_name[name],payload);timings[name].append(time.perf_counter_ns()-start)
                assert actual==(0,want)
        print("WIDE_SOURCE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"source_bytes":len(data),"runtime":{k:stats(v) for k,v in timings.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("PINNED_DRIVER_WIDE_SOURCE NOT_RUN; FULL_SELF_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
