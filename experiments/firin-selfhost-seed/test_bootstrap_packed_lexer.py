"""Packed source lexer: differential token bytes, framing boundaries, native rebuild."""
import hashlib,json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
def frame(data):
    return pack(len(data))+data+b"\0"*((-len(data))%8)
def expanded(data):
    return pack(len(data),*data)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1256)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);old=t/"old";new=t/"packed";seed=t/"seed"
        for name,dest in (("lexer_bootstrap_wide_source",old),("lexer_bootstrap_packed_source",new)):
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),dest],check=True,timeout=65)
        src=ROOT/"lexer_bootstrap_packed_source.stc"
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        parser=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        raw=src.read_bytes()
        st,tok=run(new,frame(raw));assert st==0
        assert run(old,expanded(raw))==run(seed,frame(raw))==(0,tok)
        st,d=run(parser,tok);assert st==0
        st,b=run(emit,d);assert st==0 and b==new.read_bytes()
        rebuilt=t/"rebuilt";rebuilt.write_bytes(b);rebuilt.chmod(0o700)
        st,tok2=run(rebuilt,frame(raw));assert st==0 and tok2==tok
        st,d2=run(parser,tok2);assert st==0 and d2==d
        assert run(emit,d2)==(0,b)
        print("PACKED_LEX_BOOTSTRAP",len(b),hashlib.sha256(b).hexdigest(),"byte-identical PASS",flush=True)
        def compare(data):
            want=run(old,expanded(data))
            for exe in (new,seed,rebuilt):
                assert run(exe,frame(data))==want,(len(data),data[:40],want[0])
            return want
        for lane in range(8):
            for value in range(256):
                compare(b" "*lane+bytes([value])+b"\n")
        print("PACKED_LEX_BYTE_LANES",2048,"PASS",flush=True)
        atoms=[b"let",b"abc_123",b"abcdefghijk",b"abcdefghijklmno1",b"abcdefghijklmno2",b"18446744073709551615",b"0",b"=",b"^",b"+",b"-",b"(",b")",b"\n",b"\t"]
        for _ in range(256):
            compare(b" ".join(rng.choices(atoms,k=rng.randrange(1,100))))
        for n in (0,1,7,8,9,15,16,17,16383,16384,16385,32768,65535,65536):
            data=(b" "*(n-7)+b"exit 0\n") if n>=7 else b" "*n
            assert compare(data)[0]==0
        print("PACKED_LEX_STREAMS",270,"PASS",flush=True)
        malformed=[(b"",74),(pack(1),74),(pack(9)+b" "*8,74),
                   (pack(65537),65),(pack(MAX),65),(pack(1)+b" \0\0\0\0\0\0X",65),
                   (pack(7)+b"exit 0\nX",65)]
        for payload,status in malformed:
            for exe in (new,seed,rebuilt):assert run(exe,payload)[0]==status
        print("PACKED_LEX_REJECT",len(malformed),"PASS",flush=True)
        native=t/"native"
        for n in (0,1,31,100):
            data=b"let x=input64\n"+b"set x=x+18446744073709551615\n"*n+b"write64 x\nexit 0\n"
            st,tokens=compare(data);assert st==0
            st,d=run(parser,tokens);assert st==0
            st,b=run(emit,d);assert st==0 and b[:4]==b"\x7fELF"
            native.write_bytes(b);native.chmod(0o700)
            for x in (0,MAX,rng.getrandbits(64)):assert run(native,pack(x))==(0,pack((x-n)&MAX))
        print("PACKED_LEX_NATIVE",12,"PASS",flush=True)
        for n in (1000,16033,65536):
            data=b" "*(n-7)+b"exit 0\n";a=expanded(data);b=frame(data);want=run(old,a)
            paths={"expanded":(old,a),"packed":(new,b)};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(*paths[k]);samples[k].append(time.perf_counter_ns()-start)
                    assert actual==want
            print("PACKED_LEX_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),"source_bytes":n,"frame_bytes":{"expanded":len(a),"packed":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("PACKED_CLI NOT_RUN; FULL_SELF_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
