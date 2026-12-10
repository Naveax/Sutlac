"""Exact first-seen long-identifier interning with independent collision fixtures."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
def frame(data):return pack(len(data))+data+b"\0"*((-len(data))%8)
def longname(i):return f"symbol_{i:09x}".encode()
def bucket(name):
    a=int.from_bytes(name[:8],"big");b=int.from_bytes(name[8:],"big")
    return ((a*11400714819323198485+b*14029467366897019727)&MAX)>>52
def oracle(names):
    pos=0;ids={};words=[]
    for name in names:
        if name not in ids:
            if len(ids)==2048:return 65,pack(*words)
            ids[name]=len(ids)
        words.extend((1,pos,len(name),(1<<63)+ids[name]))
        pos+=len(name)+1
    words.extend((0,pos,0,0))
    return 0,pack(*words)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1259)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);old=t/"old";new=t/"hash";seed=t/"seed"
        for name,dest in (("lexer_bootstrap_hash_intern",old),("lexer_bootstrap_adaptive_intern",new)):
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),dest],check=True,timeout=65)
        src=ROOT/"lexer_bootstrap_adaptive_intern.stc"
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        raw=src.read_bytes();st,tok=run(new,frame(raw));assert st==0
        assert run(old,frame(raw))==run(seed,frame(raw))==(0,tok)
        st,d=run(bundle/"parse_bootstrap_module",tok);assert st==0
        st,b=run(bundle/"emit_bootstrap_module",d);assert st==0 and b==new.read_bytes()
        rebuilt=t/"rebuilt";rebuilt.write_bytes(b);rebuilt.chmod(0o700)
        assert run(rebuilt,frame(raw))==(0,tok)
        print("ADAPT_INTERN_BOOTSTRAP",len(b),hashlib.sha256(b).hexdigest(),"byte-identical PASS",flush=True)
        def check(raw,want=None):
            assert len(raw)<=65536
            data=frame(raw);base=run(old,data)
            if want is not None:assert base==want
            for exe in (new,seed,rebuilt):assert run(exe,data)==base,(len(raw),base[0])
        # Preserve exact first-seen numbering; test capacity and repeated hits at capacity.
        unique=[longname(i) for i in range(2049)]
        fixtures=[unique[:n] for n in (0,1,2,31,32,33,34,127,512,1024,2047,2048,2049)]
        fixtures += [unique[:31]+[unique[0],unique[30]],unique[:32]+[unique[0],unique[31]],unique[:32]+[unique[32],unique[0],unique[31]],unique[:2048]+[unique[0],unique[2047],unique[1023]],unique[:2048]+[unique[0],unique[2048]]]
        for _ in range(128):
            names=[unique[i] for i in rng.sample(range(2048),rng.randrange(1,256))]
            names += rng.choices(names,k=rng.randrange(0,128));rng.shuffle(names);fixtures.append(names)
        # Deliberately collide in one bucket, including wraparound at bucket 4095.
        collisions=[]
        for target in (0,4095):
            names=[];i=0
            while len(names)<48 and i<1500000:
                name=longname(i);i+=1
                if bucket(name)==target:names.append(name)
            assert len(names)==48,(target,len(names))
            collisions.append(names)
            fixtures.extend([names,names+names[::-1]])
        for names in fixtures:check(b" ".join(names)+(b" " if names else b""),oracle(names))
        print("ADAPT_INTERN_SYMBOLS",len(fixtures),"streams PASS",flush=True)
        for lane in range(8):
            for value in range(256):
                check(b" "*lane+bytes([value])+b"\n")
        print("ADAPT_INTERN_BYTE_LANES",2048,"PASS",flush=True)
        for raw in (b"abcdefgh abcdefghi abcdefghij abcdefghi",b"abcdefghijklmnopq",b"123abc",b"abcdefghijk@",
                    b" "*65529+b"exit 0\n",b" "*65528+b"exit 0\n"):
            check(raw)
        for payload,status in ((b"",74),(pack(1),74),(pack(65537),65),(pack(1)+b" \0\0\0\0\0\0X",65)):
            for exe in (old,new,seed,rebuilt):assert run(exe,payload)[0]==status
        # Execute native source using long identifiers and independent arithmetic oracle.
        native=t/"native";raw=b"let long_variable=input64\nlet other_variable=input64\nset long_variable=long_variable*other_variable\nwrite64 long_variable\nexit 0\n"
        check(raw);st,tok=run(new,frame(raw));assert st==0
        st,d=run(bundle/"parse_bootstrap_module",tok);assert st==0
        st,b=run(bundle/"emit_bootstrap_module",d);assert st==0
        native.write_bytes(b);native.chmod(0o700)
        for _ in range(64):
            x,y=rng.getrandbits(64),rng.getrandbits(64)
            assert run(native,pack(x,y))==(0,pack((x*y)&MAX))
        print("ADAPT_INTERN_NATIVE",64,"PASS",flush=True)
        cases={"small":unique[:8],"31":unique[:31],"32":unique[:32],"33":unique[:33],"512":unique[:512],"2048":unique[:2048],
               "repeat":unique[:1024]+unique[:1024][::-1],"collision":collisions[1]+collisions[1][::-1]}
        for label,names in cases.items():
            data=frame(b" ".join(names)+b" ");want=oracle(names)
            paths={"parent":old,"adaptive":new};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],data);samples[k].append(time.perf_counter_ns()-start)
                    assert actual==want
            print("ADAPT_INTERN_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),"fixture":label,"names":len(names),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("ADAPT_INTERN_CLI NOT_RUN; FULL_SELF_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
