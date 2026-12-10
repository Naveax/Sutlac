"""Dual-result GF2 instruction and verified pure-operand fusion."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_clmul import product
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xC1A4B42)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,raw[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        names=("emit_bootstrap_clmul_cached","emit_bootstrap_clmul_pair","rewrite_clmul_pair")
        engines={}
        for name in names:
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        old,candidate,rw=[engines[n] for n in names]
        seed=t/"seed";rseed=t/"rseed";s2=t/"s2";s3=t/"s3"
        for name,out in ((names[1],seed),(names[2],rseed)):
            subprocess.run([cc,ROOT/(name+".stc"),"-o",out,"--wide-live-alloc"],check=True,timeout=180)
        own=ir((ROOT/(names[1]+".stc")).read_bytes())
        a=elf(candidate,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("CLMUL_PAIR_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        obj=t/"encoding.o";binary=t/"encoding.bin"
        subprocess.run(["as","--64",ROOT/"clmul_pair_reference.S","-o",obj],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",obj,binary],check=True)
        encoding=binary.read_bytes();assert len(encoding)==136
        chunks=(encoding[:88],encoding[88:])
        def rewrite(data):
            elf(old,data)
            st,new=run(rw,data);assert st==0 and run(rseed,data)==(0,new)
            elf(s3,new)
            st,again=run(rw,new);assert st==0 and again==new
            return new
        def build(data,p,q):
            new=rewrite(data);a=elf(old,data);b=elf(s3,new)
            for e in (candidate,seed,s2):assert elf(e,new)==b
            put(p,a);put(q,b)
            return new,a,b
        vals=[0,1,2,3,1<<63,MAX,0x5555555555555555,0xaaaaaaaaaaaaaaaa]+[1<<i for i in range(64)]
        pairs=[(a,b) for a in vals for b in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(1024)]
        prefix=[(11,0),(7,0),(11,0),(7,1)]
        tail=[(9,0),(1,0),(10,0)]
        def expr(mode):return [(6,0),(6,1),(27,mode),(6,0),(6,1),(28,mode)]
        ops={2:lambda a,b:(a+b)&MAX,3:lambda a,b:(a-b)&MAX,4:lambda a,b:(a*b)&MAX,5:lambda a,b:a^b}
        base=t/"base";fast=t/"fast";forced=t/"forced";cases=0
        for mode in (0,1):
            for op,calc in ops.items():
                data=framed([],[],prefix+expr(mode)+[(op,0)]+tail)
                new,a,b=build(data,base,fast)
                assert new==framed([],[],prefix+[(6,0),(6,1),(29,mode),(op,0)]+tail)
                assert chunks[mode] in b
                # Removed two 8-byte local loads and two old blocks;
                # auto: 16+72+80-88=80; scalar: 16+48+48-48=64.
                assert len(a)-len(b)==(80 if mode==0 else 64),(mode,len(a),len(b))
                paths=[base,fast]
                if mode==0:
                    assert b[176:192]==a[176:192] and b.count(b"\x0f\xa2")==1
                    assert b.count(b"\x66\x0f\x3a\x44\xc1\x00")==1
                    put(forced,b[:176]+b"\x31\xdb"+b"\x90"*14+b[192:]);paths.append(forced)
                for x,y in pairs:
                    lo,hi=product(x,y);want=0,pack(calc(lo,hi))
                    for p in paths:assert run(p,pack(x,y))==want,(p,x,y,op)
                    cases+=1
                for payload in (b"",pack(7)):
                    for p in paths:assert run(p,payload)==(74,b"")
        print("CLMUL_PAIR_BOUNDARY",cases,"paired native cases PASS",flush=True)
        for mode in (0,1):
            # A higher stack value is live through the pair and subtraction.
            data=framed([],[(2,expr(mode)+[(3,0),(18,0)])],
                prefix+[(1,17),(6,0),(6,1),(17,0),(5,0)]+tail)
            new,a,b=build(data,base,fast);assert data!=new
            for x,y in pairs[::97]:
                lo,hi=product(x,y);want=0,pack(((lo-hi)&MAX)^17)
                for p in (base,fast):assert run(p,pack(x,y))==want
            # Mixed constant/local operand forms and order.
            for x in (0,1,MAX,1<<63):
                data=framed([],[],prefix+[(1,x),(6,1),(27,mode),(1,x),(6,1),(28,mode),(5,0)]+tail)
                new,a,b=build(data,base,fast);assert new!=data
                for y in vals:
                    lo,hi=product(x,y)
                    assert run(base,pack(17,y))==run(fast,pack(17,y))==(0,pack(lo^hi))
        unchanged=[
            prefix+[(6,0),(6,1),(27,0),(6,1),(6,0),(28,0),(5,0)]+tail,
            prefix+[(6,0),(6,1),(27,0),(6,0),(6,1),(28,1),(5,0)]+tail,
            prefix+[(6,0),(6,1),(28,0),(6,0),(6,1),(27,0),(5,0)]+tail,
            [(11,0),(11,0),(27,0),(11,0),(11,0),(28,0),(5,0)]+tail,
        ]
        for body in unchanged:
            data=framed([],[],body);new,a,b=build(data,base,fast);assert new==data and a==b
        bad=[
            framed([],[],[(1,1),(29,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(29,2),(5,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(29,MAX),(5,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(29,0),(9,0),(1,0),(10,0)]),
            framed([],[],[(16,3),(1,1),(1,2),(29,0),(5,0),(10,0)]),
        ]
        for data in bad:
            for e in (candidate,seed,s2,s3):assert run(e,data)==(65,b"")
        print("CLMUL_PAIR_HOLDOUT",128,"function cases",576,"constant/local cases",len(unchanged),"fallbacks",len(bad),"rejects PASS",flush=True)
        paths={};blobs={}
        for mode in (0,1):
            body=[(11,0),(7,0),(11,0),(7,1),(11,0),(7,2),(1,0),(7,3)]
            head=len(body);body += [(6,3),(6,2),(12,0),(15,0)]+expr(mode)+[(5,0),(8,0),(6,1),(1,1),(2,0),(8,1),(6,3),(1,1),(2,0),(8,3),(16,head)]
            body[head+3]=(15,len(body));body += [(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
            p=t/("separate"+str(mode));q=t/("pair"+str(mode));new,a,b=build(framed([],[],body),p,q)
            assert a!=b
            for name,path,blob in (("separate"+str(mode),p,a),("pair"+str(mode),q,b)):
                paths[name]=path;blobs[name]=blob
        for n in (1000,100000):
            x=MAX;y=0xfedcba9876543210;payload=pack(x,y,n)
            for _ in range(n):
                lo,hi=product(x,y);x=lo^hi;y=(y+1)&MAX
            want=0,pack(x,y);samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("CLMUL_PAIR_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "iterations":n,"bytes":{k:len(v) for k,v in blobs.items()},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("SOURCE_PARSER_CLMUL NOT_RUN; TUPLE_ABI NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
