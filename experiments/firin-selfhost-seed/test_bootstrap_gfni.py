"""GFNI packed byte-matrix operation: native ISA guard, fallback, exact oracle."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_clmul import product
ROOT=pathlib.Path(__file__).parent
def oracle(x,m):
    # Intel row order: matrix byte 7-i determines output bit i.
    out=0
    for j in range(8):
        v=(x>>(8*j))&255
        for i in range(8):
            row=(m>>(8*(7-i)))&255
            out|=((v&row).bit_count()&1)<<(8*j+i)
    return out
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4144)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(raw):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,raw[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        src=ROOT/"emit_bootstrap_gfni.stc";candidate=t/"candidate";seed=t/"seed";s2=t/"s2";s3=t/"s3";parent=t/"parent"
        for source,out in ((src,candidate),(ROOT/"emit_bootstrap_clmul_pair.stc",parent)):
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,source,out],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());a=elf(candidate,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("GFNI_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        obj=t/"ref.o";binary=t/"ref.bin"
        subprocess.run(["as","--64",ROOT/"gfni_encoding_reference.S","-o",obj],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",obj,binary],check=True)
        ref=binary.read_bytes();assert len(ref)==216
        init=ref[:56];chunks=(ref[56:152],ref[152:])
        def build(data,p):
            b=elf(s3,data)
            for e in (candidate,seed,s2):assert elf(e,data)==b
            put(p,b);return b
        paths={k:t/k for k in ("auto","scalar","forced")}
        prefix=[(11,0),(7,0),(11,0),(7,1)]
        tail=[(9,0),(1,0),(10,0)]
        blobs={}
        for mode,name in enumerate(("auto","scalar")):
            data=framed([],[],prefix+[(6,0),(6,1),(30,mode)]+tail)
            assert run(parent,data)==(65,b"")
            b=build(data,paths[name]);blobs[name]=b
            assert chunks[mode] in b
            assert b.count(b"\x66\x0f\x3a\xce\xc1\x00")==(mode==0)
            if mode==0:
                assert b[176:232]==init and b.count(b"\x0f\xa2")==3
                f=b[:176]+b"\x31\xdb"+b"\x90"*54+b[232:]
                put(paths["forced"],f);blobs["forced"]=f
            else:assert b.count(b"\x0f\xa2")==0
        identity=0x0102040810204080
        assert oracle(MAX,identity)==MAX and oracle(0x123456789abcdef0,identity)==0x123456789abcdef0
        vals=[0,1,2,MAX,identity,0x8040201008040201]+[1<<i for i in range(64)]
        pairs=[(x,m) for x in vals for m in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(3000)]
        for x,m in pairs:
            want=0,pack(oracle(x,m))
            for p in paths.values():assert run(p,pack(x,m))==want,(p,x,m,want)
        for payload in (b"",pack(1),pack(1)+b"\0"):
            for p in paths.values():assert run(p,payload)==(74,b"")
        print("GFNI_BOUNDARY",len(pairs),"three-path native cases PASS",flush=True)
        # Mixed GFNI/PCLMUL flags must stay independent; calls and mmap
        # must not overwrite RBX. Force GFNI absent while preserving old
        # PCLMUL startup in a separate test-only copy.
        funcs=[(2,[(6,0),(6,1),(30,0),(18,0)])]
        body=prefix+[(1,0),(6,0),(6,1),(17,0),(23,0),
                     (1,0),(22,0),(9,0),
                     (6,0),(6,1),(29,0),(5,0),(9,0),
                     (6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
        p=t/"mixed";q=t/"mixed_no_gfni";z=t/"mixed_no_features"
        b=build(framed([1],funcs,body),p);assert b[176:232]==init
        legacy=elf(parent,framed([],[],prefix+[(6,0),(6,1),(27,0)]+tail))
        put(q,b[:176]+legacy[176:192]+b"\x90"*40+b[232:])
        put(z,b[:176]+b"\x31\xdb"+b"\x90"*54+b[232:])
        for x,m in pairs[::79]:
            lo,hi=product(x,m);want=0,pack(oracle(x,m),lo^hi,x,m)
            for v in (p,q,z):assert run(v,pack(x,m))==want
        bad=[framed([],[],[(1,1),(30,0),(10,0)]),
             framed([],[],[(1,1),(1,2),(30,2),(10,0)]),
             framed([],[],[(1,1),(1,2),(30,MAX),(10,0)]),
             framed([],[],[(16,3),(1,1),(1,2),(30,0),(9,0),(1,0),(10,0)])]
        for data in bad:
            for e in (candidate,seed,s2,s3):assert run(e,data)==(65,b"")
        legacy_cases=[ir("exit 0\n"),ir("write64 input64*3+17\nexit 0\n"),
                      ir("array a[4]\nset a[3]=7\nwrite64 a[3]\nexit 0\n")]
        for mode in (0,1):
            for op in (27,28,29):
                legacy_cases.append(framed([],[],prefix+[(6,0),(6,1),(op,mode)]+([(5,0)] if op==29 else [])+tail))
        for data in legacy_cases:assert elf(parent,data)==elf(s3,data)
        print("GFNI_HOLDOUT",len(pairs[::79]),"mixed three-path cases",len(bad),"rejects",len(legacy_cases),"legacy identities PASS",flush=True)
        for mode,name in enumerate(("auto","scalar")):
            body=prefix+[(11,0),(7,2),(1,0),(7,3)]
            head=len(body);body += [(6,3),(6,2),(12,0),(15,0),
                        (6,0),(6,1),(30,mode),(8,0),
                        (6,1),(1,1),(2,0),(8,1),
                        (6,3),(1,1),(2,0),(8,3),(16,head)]
            body[head+3]=(15,len(body));body += [(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
            b=build(framed([],[],body),paths[name]);blobs[name]=b
            if mode==0:
                f=b[:176]+b"\x31\xdb"+b"\x90"*54+b[232:];put(paths["forced"],f);blobs["forced"]=f
        info=pathlib.Path("/proc/cpuinfo").read_text().splitlines()
        cpu=next((l.split(":",1)[1].strip() for l in info if l.startswith("model name")),"unknown")
        flags=[set(l.split(":",1)[1].split()) for l in info if l.startswith("flags")]
        gfni=bool(flags) and all("gfni" in f for f in flags)
        print("GFNI_HOST_FEATURE",gfni,"hardware path eligible" if gfni else "hardware path NOT_RUN",flush=True)
        for n in (1000,10000):
            x=MAX;m=0xfedcba9876543210;payload=pack(x,m,n)
            for _ in range(n):x=oracle(x,m);m=(m+1)&MAX
            want=0,pack(x,m);samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("GFNI_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":cpu,"host_gfni":gfni,"iterations":n,"bytes":{k:len(v) for k,v in blobs.items()},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GFNI_SOURCE_PARSER NOT_RUN; GENERAL_MATRIX NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
