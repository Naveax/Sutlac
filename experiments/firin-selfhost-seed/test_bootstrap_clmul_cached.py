"""GF(2) carry-less IR operations; exact native oracle and safe ISA dispatch."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def product(a,b):
    result=0
    for i in range(64):
        if b>>i&1:result^=a<<i
    return result&MAX,result>>64

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xC1A4B40)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";old=bundle/"emit_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,raw[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        src=ROOT/"emit_bootstrap_clmul_cached.stc";candidate=t/"candidate";seed=t/"seed";s2=t/"s2";s3=t/"s3"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,candidate],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());a=elf(candidate,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("CACHED_CLMUL_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        def build(data,path):
            b=elf(s3,data)
            for e in (candidate,seed,s2):assert elf(e,data)==b
            put(path,b);return b
        reference=t/"reference";put(reference,elf(old,ir((ROOT/"gf2_carryless128.stc").read_bytes())))
        paths={k:t/k for k in ("auto","scalar")}
        reference_obj=t/"encoding.o";reference_bin=t/"encoding.bin"
        subprocess.run(["as","--64",ROOT/"clmul_cached_reference.S","-o",reference_obj],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",reference_obj,reference_bin],check=True)
        encoding=reference_bin.read_bytes()
        assert len(encoding)==264
        init=encoding[:16]
        chunks=((encoding[16:88],encoding[88:168]),(encoding[168:216],encoding[216:264]))
        previous=t/"previous"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_clmul.stc",previous],check=True,timeout=65)
        forced=t/"forced"
        blobs={}
        for mode,name in enumerate(paths):
            data=framed([],[],[(11,0),(7,0),(11,0),(7,1),
                (6,0),(6,1),(27,mode),(9,0),(6,0),(6,1),(28,mode),(9,0),(1,0),(10,0)])
            assert run(old,data)==(65,b"")
            blobs[name]=build(data,paths[name])
            assert (b"\x66\x0f\x3a\x44\xc1\x00" in blobs[name])==(mode==0)
            assert blobs[name].count(b"\x0f\xa2")== (1 if mode==0 else 0)
            assert all(chunk in blobs[name] for chunk in chunks[mode])
            if mode==0:
                assert blobs[name][176:192]==init
                # Test-only copy forces absent feature bit at original entry.
                put(forced,blobs[name][:176]+b"\x31\xdb"+b"\x90"*14+blobs[name][192:])
            else:
                assert elf(previous,data)==blobs[name]
        vals=[0,1,2,3,1<<63,MAX,0x5555555555555555,0xaaaaaaaaaaaaaaaa]+[1<<i for i in range(64)]
        pairs=[(a,b) for a in vals for b in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(1024)]
        for i,(a,b) in enumerate(pairs):
            want=0,pack(*product(a,b));payload=pack(a,b)
            for p in (*paths.values(),forced):assert run(p,payload)==want,(p,a,b,want)
            if i%16==0:assert run(reference,payload)==want
        for payload in (b"",pack(7),pack(7)+b"\0"*7):
            for p in (*paths.values(),reference,forced):assert run(p,payload)==(74,b"")
        print("CACHED_CLMUL_BOUNDARY",len(pairs),"auto/scalar native pairs PASS",flush=True)
        # Earlier-defined functions, nested operand evaluation, live main locals,
        # arrays and repeated invocation of both modes.
        for mode in (0,1):
            funcs=[(2,[(6,0),(6,1),(27,mode),(18,0)]),
                   (2,[(6,0),(6,1),(28,mode),(18,0)])]
            body=[(11,0),(7,0),(11,0),(7,1),(1,17),(7,2),
                  (1,0),(6,0),(6,1),(17,0),(23,0),
                  (1,0),(22,0),(9,0),
                  (6,0),(6,1),(17,1),(6,2),(5,0),(9,0),
                  (6,0),(9,0),(6,1),(9,0),(6,2),(9,0),(1,0),(10,0)]
            p=t/("calls"+str(mode));blob=build(framed([1],funcs,body),p)
            checks=[p]
            if mode==0:
                assert blob[176:192]==init and blob.count(b"\x0f\xa2")==1
                q=t/"forced_calls";put(q,blob[:176]+b"\x31\xdb"+b"\x90"*14+blob[192:]);checks.append(q)
            for a,b in pairs[::97]:
                lo,hi=product(a,b)
                for q in checks:assert run(q,pack(a,b))==(0,pack(lo,hi^17,a,b,17))
        # New ops have two input operands, one result and bounded mode.
        bad=[]
        for op in (27,28):
            bad += [framed([],[],[(1,1),(op,0),(10,0)]),
                    framed([],[],[(1,1),(1,2),(op,2),(10,0)]),
                    framed([],[],[(1,1),(1,2),(op,MAX),(10,0)]),
                    framed([],[],[(16,2),(1,1),(1,2),(op,0),(10,0)])]
        for data in bad:
            for e in (candidate,seed,s2,s3):assert run(e,data)==(65,b"")
        # Legacy modules remain byte-identical to the immediate parent.
        parent=t/"parent"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_lea.stc",parent],check=True,timeout=65)
        for src in ("exit 0\n","write64 input64*3+17\nexit 0\n","array a[8]\nset a[3]=input64\nwrite64 a[3]\nexit 0\n"):
            data=ir(src);assert elf(parent,data)==elf(s3,data)
        print("CACHED_CLMUL_HOLDOUT",2*len(pairs[::97]),"call cases",len(bad),"rejects, 3 legacy identities PASS",flush=True)
        # Repeated dependent GF2 operations. Compare cached feature, forced fallback, scalar-only and original
        # per-operation CPUID including setup and process overhead.
        for mode,name in enumerate(paths):
            body=[(11,0),(7,0),(11,0),(7,1),(11,0),(7,2),(1,0),(7,3)]
            head=len(body)
            body += [(6,3),(6,2),(12,0),(15,0),
                     (6,0),(6,1),(27,mode),(6,0),(6,1),(28,mode),(5,0),(8,0),
                     (6,1),(1,1),(2,0),(8,1),
                     (6,3),(1,1),(2,0),(8,3),(16,head)]
            body[head+3]=(15,len(body))
            body += [(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
            data=framed([],[],body)
            blobs[name]=build(data,paths[name])
            if mode==0:
                assert blobs[name][176:192]==init and blobs[name].count(b"\x0f\xa2")==1
                p=t/"per_op";put(p,elf(previous,data))
                put(forced,blobs[name][:176]+b"\x31\xdb"+b"\x90"*14+blobs[name][192:])
        paths["per_op"]=p
        blobs["per_op"]=p.read_bytes()
        paths["forced"]=forced
        blobs["forced"]=forced.read_bytes()
        cpuinfo=pathlib.Path("/proc/cpuinfo").read_text().splitlines()
        cpu=next((l.split(":",1)[1].strip() for l in cpuinfo if l.startswith("model name")),"unknown")
        flags=next((l.split(":",1)[1].split() for l in cpuinfo if l.startswith("flags")),[])
        for n in (1000,100000):
            a=MAX;b=0xfedcba9876543210;payload=pack(a,b,n)
            for _ in range(n):
                lo,hi=product(a,b);a=lo^hi;b=(b+1)&MAX
            want=0,pack(a,b);samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("CACHED_CLMUL_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"host_pclmulqdq":"pclmulqdq" in flags,
                "iterations":n,"bytes":{k:len(v) for k,v in blobs.items()},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("SOURCE_PARSER_CLMUL NOT_RUN; NON_PCACHED_CLMUL_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
