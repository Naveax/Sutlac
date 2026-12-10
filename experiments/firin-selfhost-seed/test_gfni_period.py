"""Bounded eventual matrix period: independent column oracle and native gate."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_gfni import oracle
from test_gfni_power import power,source,apply_byte
from test_gfni_special import matrix,IDENT
ROOT=pathlib.Path(__file__).parent

def period(m):
    unit=tuple(1<<j for j in range(8))
    cols=tuple(oracle(c,m)&255 for c in unit)
    cur=unit;seen=[]
    for j in range(17):
        if cur in seen:
            mu=seen.index(cur)
            return mu,j-mu
        seen.append(cur)
        cur=tuple(apply_byte(c,cols) for c in cur)
    return None

def permutation(parts):
    cols=[];start=0
    for n in parts:
        cols.extend(1<<(start+(j+1)%n) for j in range(n))
        start+=n
    cols.extend(1<<j for j in range(start,8))
    return matrix(tuple(cols))

def nilpotent(n):
    return matrix(tuple((1<<(j+1)) if j+1<n else 0 for j in range(8)))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4150)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";engines={}
        for name in ("parse_bootstrap_gfni","emit_bootstrap_gfni","rewrite_gfni_power_compact","rewrite_gfni_period"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parser,emit,compact,rw=engines.values();seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_gfni_period.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parser,tok);assert st==0,(st,s[:120]);return data
        def elf(data):
            st,b=run(emit,data);assert st==0 and b[:4]==b"\x7fELF",(st,data[:80]);return b
        paths={k:t/k for k in ("base","compact","period")}
        def build(data):
            a=elf(data)
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            b=elf(new);assert run(rw,new)==(0,new)
            st,c=run(compact,data);assert st==0
            for k,blob in zip(paths,(a,elf(c),b)):
                p=paths[k];p.write_bytes(blob);p.chmod(0o700)
            return new
        mats={permutation((j,)) for j in range(3,9)}
        mats|={permutation(p) for p in ((3,4),(3,5),(2,5),(2,3,3),(2,3))}
        mats|={nilpotent(j) for j in range(2,9)}
        # Mixed nilpotent prefix and independent cycle in a disjoint block.
        for k in range(2,6):
            for p in range(2,9-k):
                cols=[1<<(j+1) if j+1<k else 0 for j in range(k)]
                cols.extend(1<<(k+(j+1)%p) for j in range(p))
                cols.extend(1<<j for j in range(k+p,8))
                mats.add(matrix(cols))
        # Conjugate by permutations to vary row/column order without
        # changing power period. Avoid relying on only sparse canonical forms.
        for m in list(mats):
            for _ in range(2):
                perm=list(range(8));rng.shuffle(perm)
                cols=[0]*8
                for j in range(8):
                    c=oracle(1<<j,m)&255
                    cols[perm[j]]=sum(((c>>q)&1)<<perm[q] for q in range(8))
                mats.add(matrix(cols))
        # A mixed prefix+period with first repeat at exactly 16:
        # length-1 nilpotent block and disjoint cycles 3,5 need 9 dims,
        # so instead use a 4-dimensional order-15 LFSR and a 1-dim zero.
        cols=[2,4,8,3,0,1<<5,1<<6,1<<7]
        edge=matrix(cols);assert period(edge)==(1,15);mats.add(edge)
        mats=sorted(m for m in mats if period(m) and sum(period(m))>=3)
        assert any(sum(period(m))==16 for m in mats)
        cases=huge=0
        for mode,name in enumerate(("gfni8","gfnis8")):
            for m in mats:
                mu,lam=period(m);raw=ir(source(name,m));new=build(raw)
                assert len(new)-len(raw)==23*16
                for i,n in [(0,0),(9,2),(0,1),(0,mu),(0,mu+lam-1),(0,mu+lam),
                            (0,mu+lam+1),(MAX-17,MAX),(17,91)]:
                    x=rng.getrandbits(64);k=max(0,n-i)
                    residual=k if k<mu else mu+(k-mu)%lam
                    assert residual<=15
                    y=x
                    for _ in range(k):y=oracle(y,m)
                    assert y==power(x,m,residual)==power(x,m,k)
                    want=0,pack(y,max(i,n))
                    for p in paths.values():assert run(p,pack(x,i,n))==want,(m,i,n,p)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX,0)]:
                    x=rng.getrandbits(64);want=0,pack(power(x,m,max(0,n-i)),max(i,n))
                    for k in ("compact","period"):assert run(paths[k],pack(x,i,n))==want
                    huge+=1
                for payload in (b"",pack(7),pack(7,1)):
                    for p in paths.values():assert run(p,payload)==(74,b"")
        print("GFNI_PERIOD_BOUNDARY",len(mats),"matrices",cases,"bounded triples",huge,"huge pairs PASS",flush=True)
        rejected=0
        for m in [IDENT,0,0x8040201008040201]+[rng.getrandbits(64) for _ in range(64)]:
            p=period(m)
            if p and sum(p)>=3:continue
            raw=ir(source("gfni8",m));assert build(raw)==raw
            x=rng.getrandbits(64);want=0,pack(power(x,m,13),13)
            for exe in paths.values():assert run(exe,pack(x,0,13))==want
            rejected+=1
        m=permutation((3,5))
        fixtures=[
            (source("gfni8","input64"),[7,0,2,m,m],(0,pack(power(7,m,2),2)),False),
            (source("gfni8",m).replace("i=i+1","i=i+2"),[7,0,2],(0,pack(power(7,m,1),2)),False),
            (source("gfni8",m).replace("set i=i+1","write64 x\nset i=i+1"),[7,0,2],(0,pack(power(7,m,1),power(7,m,2),power(7,m,2),2)),False),
            (f"fn f(x,n)\nlet y=x\nlet i=0\nwhile i<n\nset y=gfni8(y,{m})\nset i=i+1\nend\nreturn y\nend\nwrite64 f(7,3)\nexit 0\n",[],(0,pack(power(7,m,3))),False),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{m})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[0],(0,pack(19,0)),True),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{m})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[1],(0,pack(power(7,m,3),3)),True),
            (f"let x=7\nlet i=0\nlet n=3\nlet j=0\nlet z=5\nwhile j<z\nset i=0\nwhile i<n\nset x=gfnis8(x,{m})\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nwrite64 i\nexit 0\n",[],(0,pack(power(7,m,15),3)),True),
        ]
        for src,v,w,changed in fixtures:
            raw=ir(src);new=build(raw);assert (raw!=new)==changed
            for p in paths.values():assert run(p,pack(*v))==w,(src,w)
        pre=[(1,7),(7,0),(1,0),(7,1),(1,1),(7,2)]
        def loop(h):
            return [(6,1),(6,2),(12,0),(15,h+13),(6,0),(1,m),(30,0),(8,0),
                    (6,1),(1,1),(2,0),(8,1),(16,h)]
        for pairs in (4083,4071):
            tail=[(6,0)]+[(1,0),(2,0)]*pairs+[(9,0),(6,1),(9,0),(1,0),(10,0)]
            body=pre+loop(len(pre))+tail
            raw=framed([],[],body);new=build(raw)
            assert (raw!=new)==(len(body)+23<=8191)
            for p in paths.values():assert run(p,b"")== (0,pack(power(7,m,1),1))
        h=len(pre)+1
        raw=framed([],[],pre+[(16,h+4)]+loop(h)+[(6,0),(9,0),(1,0),(10,0)])
        assert build(raw)==raw
        print("GFNI_PERIOD_HOLDOUT",rejected,"non-admitted",len(fixtures),"programs",3,"capacity/entry cases PASS",flush=True)
        for mode,name in enumerate(("gfni8","gfnis8")):
            for m in (permutation((3,5)),edge,nilpotent(8)):
                build(ir(source(name,m)))
                x=MAX;n=100000;payload=pack(x,0,n);want=0,pack(power(x,m,n),n)
                samples={k:[] for k in paths}
                for _ in range(31):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                        assert actual==want;samples[k].append(elapsed)
                print("GFNI_PERIOD_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                    "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                    "mode":mode,"period":period(m),"iterations":n,
                    "bytes":{k:p.stat().st_size for k,p in paths.items()},
                    "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MATRIX_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
