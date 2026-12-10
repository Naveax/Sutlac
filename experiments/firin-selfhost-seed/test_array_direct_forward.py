"""Direct array operands and adjacent store forwarding: native oracle.
Original IR must pass pinned verifier before any rewrite. The original
mmap allocation and every store stay observable; no MMU tricks.
"""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xA2235)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";verify=bundle/"emit_bootstrap_module"
        names=("emit_bootstrap_strength","emit_bootstrap_array_direct","rewrite_array_forward")
        built={}
        for name in names:
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            built[name]=out
        old=built[names[0]];direct=built[names[1]];rw=built[names[2]]
        cseed=t/"cseed";rseed=t/"rseed"
        for src,out in ((names[1],cseed),(names[2],rseed)):
            subprocess.run([cc,ROOT/(src+".stc"),"-o",out,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s if isinstance(s,bytes) else s.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,raw[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b))
            return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        own=ir((ROOT/(names[1]+".stc")).read_bytes())
        s2=t/"s2";s3=t/"s3";a=elf(direct,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(cseed,own)
        print("ARRAY_DIRECT_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in ("strength","direct","forward")}
        def build(data):
            elf(verify,data)
            st,new=run(rw,data);assert st==0 and run(rseed,data)==(0,new)
            elf(verify,new)
            a=elf(old,data);b=elf(s3,data);c=elf(s3,new)
            for e in (direct,cseed,s2):assert elf(e,data)==b and elf(e,new)==c
            for k,v in zip(paths,(a,b,c)):put(paths[k],v)
            return new,a,b,c
        def check(data,values,want):
            result=build(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return result
        cases=0
        for length in (1,2,7,16,4096,8192):
            sizes=[length]*16
            for arr in (0,1,7,15):
                for index in sorted(set([0,length//2,length-1])):
                    disp=(arr*length+index)*8
                    for x in (0,1,MAX,1<<63,rng.getrandbits(64)):
                        raw=framed(sizes,[],[(1,index),(1,x),(23,arr),(1,index),(22,arr),(9,0),(1,0),(10,0)])
                        new,a,b,c=check(raw,[],(0,pack(x)))
                        assert new!=raw
                        assert len(a)-len(b)==64,(len(a),len(b))
                        assert b"\x41\xff\xb4\x24"+struct.pack("<I",disp) in b
                        assert b"\x41\x8f\x84\x24"+struct.pack("<I",disp) in b
                        assert len(b"\x41\xff\xb4\x24"+struct.pack("<I",disp))==8
                        assert b"\x41\xff\xb4\x24"+struct.pack("<I",disp) not in c
                        assert run(rw,new)==(0,new)
                        cases+=1
                    raw=framed(sizes,[],[(11,0),(7,0),(1,index),(6,0),(23,arr),(1,index),(22,arr),(9,0),(1,0),(10,0)])
                    x=rng.getrandbits(64);new,a,b,c=check(raw,[x],(0,pack(x)))
                    assert new!=raw and len(a)-len(b)==64
                    cases+=1
                for index in (length,MAX,1<<63):
                    raw=framed(sizes,[],[(1,index),(22,arr),(9,0),(1,0),(10,0)])
                    new,a,b,c=check(raw,[],(76,b""));assert raw==new and a==b==c
                    raw=framed(sizes,[],[(1,index),(1,7),(23,arr),(1,index),(22,arr),(9,0),(1,0),(10,0)])
                    new,a,b,c=check(raw,[],(76,b""));assert raw==new and a==b==c
                    cases+=2
        print("ARRAY_DIRECT_BOUNDARY",cases,"three-way native cases PASS",flush=True)
        good=[
            ("array a[4]\nlet x=input64\nset a[3]=x\nwrite64 a[3]\nexit 0\n",[MAX],(0,pack(MAX)),True),
            ("array a[4]\nlet x=input64\nset a[3]=x\nset x=17\nwrite64 a[3]\nexit 0\n",[MAX],(0,pack(MAX)),False),
            ("array a[4]\narray b[4]\nset a[3]=7\nwrite64 b[3]\nexit 0\n",[],(0,pack(0)),False),
            ("array a[4]\nset a[3]=7\nwrite64 a[2]\nexit 0\n",[],(0,pack(0)),False),
            ("array a[4]\nset a[3]=input64\nwrite64 a[3]\nexit 0\n",[MAX],(0,pack(MAX)),False),
            ("array a[4]\nset a[input64]=input64\nwrite64 a[input64]\nexit 0\n",[3,MAX,3],(0,pack(MAX)),False),
            ("array a[1]\nset a[1]=input64\nexit 0\n",[],(74,b""),False),
            ("array a[1]\nset a[1]=input64\nexit 0\n",[7],(76,b""),False),
            ("array a[4]\nif input64==1\nset a[3]=7\nend\nwrite64 a[3]\nexit 0\n",[0],(0,pack(0)),False),
            ("array a[4]\nif input64==1\nset a[3]=7\nend\nwrite64 a[3]\nexit 0\n",[1],(0,pack(7)),False),
            ("array a[4]\nlet i=0\nlet x=0\nwhile i<17\nset a[3]=i\nset x=a[3]\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(16)),True),
            ("fn f(x)\nreturn x+7\nend\narray a[4]\nset a[1]=11\nwrite64 f(a[1])\nexit 0\n",[],(0,pack(18)),True),
        ]
        for src,v,w,changed in good:
            data=ir(src);new,*_=check(data,v,w);assert (new!=data)==changed,(src,changed)
        # External branch to the immediately following load must block forwarding.
        raw=framed([4],[],[(1,0),(7,0),(16,6),(1,3),(1,7),(23,0),
                            (1,3),(22,0),(9,0),(1,0),(10,0)])
        new,*_=check(raw,[],(0,pack(0)));assert raw==new
        for _ in range(80):
            state=[[0]*8,[0]*11];lines=["array a[8]","array b[11]"];expected=[]
            for j in range(24):
                ai=rng.randrange(2);i=rng.randrange(len(state[ai]));v=rng.getrandbits(64);name="ab"[ai]
                lines.append(f"set {name}[{i}]={v}");state[ai][i]=v
                if j%3==0:lines.append(f"write64 {name}[{i}]");expected.append(v)
                else:
                    bi=rng.randrange(2);k=rng.randrange(len(state[bi]));lines.append(f"write64 {'ab'[bi]}[{k}]");expected.append(state[bi][k])
            lines.append("exit 0")
            check(ir("\n".join(lines)+"\n"),[],(0,pack(*expected)))
        malformed=[
            framed([],[],[(1,0),(22,0),(9,0),(1,0),(10,0)]),
            framed([1],[],[(22,0),(9,0),(1,0),(10,0)]),
            framed([1],[],[(1,0),(23,0),(1,0),(10,0)]),
            framed([1],[],[(1,0),(1,7),(23,MAX),(1,0),(10,0)]),
            framed([1],[],[(16,2),(1,0),(22,0),(9,0),(1,0),(10,0)]),
            framed([1],[(0,[(1,0),(22,0),(18,0)])],[(1,0),(10,0)]),
        ]
        for raw in malformed:
            for e in (verify,old,direct,cseed,s2,s3):assert run(e,raw)==(65,b"")
        print("ARRAY_DIRECT_HOLDOUT",len(good)+81,"programs",len(malformed),"malformed rejects PASS",flush=True)
        src="array a[4]\nlet x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset a[3]=x\nset x=a[3]+17\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        new,a,b,c=build(ir(src))
        x=MAX;n=100000;payload=pack(x,n);want=0,pack((x+n*17)&MAX)
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        print("ARRAY_DIRECT_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
            "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
            "iterations":n,"bytes":dict(zip(paths,map(len,(a,b,c)))),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_ARRAY_ELIMINATION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
