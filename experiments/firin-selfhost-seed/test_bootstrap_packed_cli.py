"""Pinned packed-source Python-free CLI: rebuild, boundary and custody gates."""
import hashlib,json,os,pathlib,random,shutil,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
NAMES=("lexer_bootstrap","parse_bootstrap_module","emit_bootstrap_module")
SOURCES=("lexer_bootstrap_packed_source.stc","parse_bootstrap_wide_source.stc","emit_bootstrap_module.stc")
HASHES=("e5324984b2bccbcf567cc3bc22053025dea22557d4a996128275ca0088c9d898","da5e3715d63fca697dcb35ad136b26ff6c02e639d8606ca54d96ef04a6e280dc","2cd566d4c1a29b3b8f3194a93dbb3a07f968f71f0c87a63462213bbba83f73cf")
DRIVER=ROOT/"sutlac-bootstrap-packed-source.sh"
def main():
    bundle=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xB1257)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory(prefix="packed-source-cli ") as td:
        t=pathlib.Path(td);stage2=t/"stage 2";stage3=t/"stage 3";stage2.mkdir();stage3.mkdir()
        def invoke(driver,components,source,out,status=0):
            q=subprocess.run(["/bin/bash",driver,components,source,out],capture_output=True,timeout=65)
            assert q.returncode==status,(source,q.returncode,q.stderr)
            assert q.stdout==b""
            if status==0:assert q.stderr==b"" and out.is_file() and out.stat().st_mode&0o777==0o700
            return q
        for name,source,sha in zip(NAMES,SOURCES,HASHES):
            p=stage2/name
            invoke(bundle/"sutlac-bootstrap.sh",bundle,ROOT/source,p)
            assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        # Rebuild the actual widened components using only the wide CLI and pinned native executables.
        for name,source,sha in zip(NAMES,SOURCES,HASHES):
            p=stage3/name
            invoke(DRIVER,stage2,ROOT/source,p)
            assert p.read_bytes()==(stage2/name).read_bytes()
            assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        shutil.rmtree(stage2)
        print("PACKED_CLI_REBUILD",3,"byte-identical pinned components PASS",flush=True)
        source=t/"program with spaces.stc";out=t/"native output"
        def check(raw,values,want):
            source.write_bytes(raw);out.unlink(missing_ok=True)
            invoke(DRIVER,stage3,source,out)
            assert run(out,pack(*values))==want
            return out.read_bytes()
        small=b"let x=input64\nwrite64 x+1\nexit 0\n"
        orig=check(small,[MAX],(0,pack(0)))
        ncase=0
        for size in (33,34,35,36,37,38,39,40,16383,16384,16385,32768,65535,65536):
            for left in (True,False):
                pad=b" "*(size-len(small));raw=pad+small if left else small+pad
                assert check(raw,[MAX],(0,pack(0)))==orig
                ncase+=1
        for count in (600,700,900):
            raw=b"let x=input64\n"+b"set x=x+18446744073709551615\n"*count+b"write64 x\nexit 0\n"
            for x in (0,MAX,rng.getrandbits(64)):
                check(raw,[x],(0,pack((x-count)&MAX)));ncase+=1
        # A 16 KiB compiler source, now padded beyond the old framing ceiling.
        raw=(ROOT/"emit_bootstrap_regfold.stc").read_bytes()
        assert len(raw)==16384
        source.write_bytes(raw+b" "*16384);out.unlink(missing_ok=True)
        invoke(DRIVER,stage3,source,out)
        base=t/"original-emitter"
        invoke(bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_regfold.stc",base)
        assert out.read_bytes()==base.read_bytes()
        ncase+=1
        print("PACKED_CLI_NATIVE",ncase,"programs PASS",flush=True)
        reject=0
        for raw in (b"",b"exit 0",b"exit 0\n\x00",b" "*65530+b"exit 0\n",b"\n"*8192+small,b"let x=1\nexit y\n"):
            source.write_bytes(raw);out.unlink(missing_ok=True)
            invoke(DRIVER,stage3,source,out,65);assert not out.exists();reject+=1
        source.write_bytes(b"exit 0\n");out.write_bytes(b"keep")
        invoke(DRIVER,stage3,source,out,73);assert out.read_bytes()==b"keep";out.unlink();reject+=1
        out.symlink_to(t/"missing");invoke(DRIVER,stage3,source,out,73);assert out.is_symlink();out.unlink();reject+=1
        damaged=t/"damaged";shutil.copytree(stage3,damaged)
        (damaged/NAMES[1]).write_bytes(b"corrupt")
        invoke(DRIVER,damaged,source,out,65);assert not out.exists();reject+=1
        (damaged/NAMES[1]).unlink()
        invoke(DRIVER,damaged,source,out,66);assert not out.exists();reject+=1
        invoke(DRIVER,stage3,t/"missing",out,66);assert not out.exists();reject+=1
        args=["/bin/bash",DRIVER,stage3,source,out]
        a=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        b=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        a.communicate(timeout=65);b.communicate(timeout=65)
        assert sorted([a.returncode,b.returncode])==[0,73]
        assert run(out,b"")== (0,b"")
        assert not list(t.glob(".sutlac-bootstrap.*"))
        print("PACKED_CLI_REJECT",reject,"exclusive race PASS",flush=True)
        # Same parser/emitter and exact source; change only framing/lexer.
        wide=t/"wide";wide.mkdir()
        for name in NAMES[1:]:shutil.copy2(stage3/name,wide/name)
        invoke(bundle/"sutlac-bootstrap.sh",bundle,ROOT/"lexer_bootstrap_wide_source.stc",wide/NAMES[0])
        wdriver=ROOT/"sutlac-bootstrap-wide-source.sh"
        fixtures=[("small",small),("16k",b" "*16000+small),("64k",b" "*(65536-len(small))+small),
                  ("dense",b"let x=input64\n"+b"set x=x+18446744073709551615\n"*900+b"write64 x\nexit 0\n")]
        for label,raw in fixtures:
            source.write_bytes(raw);out.unlink(missing_ok=True)
            invoke(wdriver,wide,source,out);expected=out.read_bytes()
            results={"expanded":[],"packed":[]};drivers={"expanded":(wdriver,wide),"packed":(DRIVER,stage3)}
            for _ in range(31):
                order=list(results);rng.shuffle(order)
                for k in order:
                    out.unlink(missing_ok=True)
                    start=time.perf_counter_ns();invoke(*drivers[k],source,out);results[k].append(time.perf_counter_ns()-start)
                    assert out.read_bytes()==expected
            print("PACKED_CLI_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),"fixture":label,"source_bytes":len(raw),"runtime":{k:stats(v) for k,v in results.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("PACKED_SOURCE_PYTHON_FREE_CLI PASS; NATIVE_SINGLE_EXECUTABLE_DRIVER NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
