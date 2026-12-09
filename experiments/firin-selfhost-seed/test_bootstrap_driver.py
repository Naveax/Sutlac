"""Python is only the independent test harness; the CLI invokes no Python/Stage0."""
import hashlib
import pathlib
import random
import shutil
import os
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import NAMES

ROOT=pathlib.Path(__file__).parent
DRIVER=ROOT/"sutlac-bootstrap.sh"
HASHES=(
    "560f288c3ab133179c9798deee6404435af4c48cfced7b72529607e8929a5db7",
    "e8fb7d552c315d7dffb6554cea558d0779bb79010ca78e9588ae800feb9dc380",
    "2cd566d4c1a29b3b8f3194a93dbb3a07f968f71f0c87a63462213bbba83f73cf",
)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve() if len(sys.argv)==3 else None
    rng=random.Random(0xB15020)
    with tempfile.TemporaryDirectory(prefix="sutlac driver ") as td:
        t=pathlib.Path(td)
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            root=t/mode;root.mkdir()
            seed=root/"stage1";seed.mkdir()
            stage2=root/"stage 2";stage2.mkdir()
            stage3=root/"stage 3";stage3.mkdir()
            for name in NAMES:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",seed/name,mode],check=True,timeout=180)
            for name,sha in zip(NAMES,HASHES):
                raw=(ROOT/(name+".stc")).read_bytes()
                st,tokens=run(seed/NAMES[0],pack(len(raw),*raw));assert st==0
                st,ir=run(seed/NAMES[1],tokens);assert st==0
                st,elf=run(seed/NAMES[2],ir);assert st==0
                assert hashlib.sha256(elf).hexdigest()==sha
                out=stage2/name;out.write_bytes(elf);out.chmod(0o700)
            # Stage1 is no longer accessible. No Stage0 invocation after this point.
            for name in NAMES:(seed/name).unlink()
            seed.rmdir()
            def args(components,source,out):
                return ["/bin/bash",DRIVER,components,source,out]
            def compile_file(components,source,out,status=0):
                q=subprocess.run(args(components,source,out),capture_output=True,timeout=65)
                assert q.returncode==status,(mode,source,q.returncode,q.stderr)
                assert not q.stdout
                if status==0:assert q.stderr==b"" and out.is_file()
                return q
            for name,sha in zip(NAMES,HASHES):
                out=stage3/name
                compile_file(stage2,ROOT/(name+".stc"),out)
                assert hashlib.sha256(out.read_bytes()).hexdigest()==sha
                assert out.read_bytes()==(stage2/name).read_bytes()
            src=root/"program with spaces.stc";out=root/"native output"
            cases=rejects=0
            good=[
                (b"exit 0\n",[],(0,b"")),
                (b"write64 input64%7\nexit 0\n",[MAX],(0,pack(MAX%7))),
                (b"array a[8192]\nset a[8191]=input64\nwrite64 a[8191]\nexit 0\n",[MAX],(0,pack(MAX))),
                (b" "*16377+b"exit 0\n",[],(0,b"")),
                (b"write64 9\nwrite64 1%0\nexit 0\n",[],(75,pack(9))),
            ]
            for _ in range(24):
                a,b=rng.getrandbits(64),rng.getrandbits(64)
                k=rng.randrange(64)
                good.append((f"let x=input64\nwrite64 shl64(x+input64,{k})\nexit 0\n".encode(),[a,b],(0,pack(((a+b)<<k)&MAX))))
            for raw,values,want in good:
                src.write_bytes(raw);out.unlink(missing_ok=True)
                compile_file(stage3,src,out)
                assert out.stat().st_mode&0o777==0o700
                assert run(out,pack(*values))==want
                cases+=1
            for raw in [b"",b"exit 0",b"exit 0\n\x00",b"\xff",b" "*16378+b"exit 0\n",b"let x=1\nexit y\n"]:
                src.write_bytes(raw);out.unlink(missing_ok=True)
                compile_file(stage3,src,out,65);assert not out.exists()
                rejects+=1
            src.write_bytes(b"exit 0\n")
            out.write_bytes(b"keep me")
            compile_file(stage3,src,out,73);assert out.read_bytes()==b"keep me";rejects+=1
            out.unlink();out.symlink_to(root/"missing")
            compile_file(stage3,src,out,73);assert out.is_symlink();out.unlink();rejects+=1
            out.mkdir()
            compile_file(stage3,src,out,73);assert not list(out.iterdir());out.rmdir();rejects+=1
            compile_file(stage3,root/"missing",out,66);assert not out.exists();rejects+=1
            damaged=root/"damaged";damaged.mkdir()
            for name in NAMES:
                (damaged/name).write_bytes((stage3/name).read_bytes())
            (damaged/NAMES[1]).write_bytes(b"not executable")
            compile_file(damaged,src,out,65);assert not out.exists();rejects+=1
            (damaged/NAMES[1]).unlink()
            compile_file(damaged,src,out,66);assert not out.exists();rejects+=1
            # Exactly one competing writer may publish, with no replacement.
            a=subprocess.Popen(args(stage3,src,out),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            b=subprocess.Popen(args(stage3,src,out),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            a.communicate(timeout=65);b.communicate(timeout=65)
            assert sorted([a.returncode,b.returncode])==[0,73],(a.returncode,b.returncode)
            assert run(out,b"")== (0,b"")
            assert not list(root.glob(".sutlac-bootstrap.*"))
            if bundle is not None and mode=="--wide-live-alloc":
                bundle.mkdir(parents=True,exist_ok=False)
                for name in NAMES:
                    shutil.copy2(stage3/name,bundle/name)
                    shutil.copy2(ROOT/(name+".stc"),bundle/(name+".stc"))
                shutil.copy2(DRIVER,bundle/DRIVER.name)
                (bundle/DRIVER.name).chmod(0o700)
                (bundle/"README.md").write_text(
                    "# Experimental SUTLAC bootstrap bundle\n\n"
                    "Linux x86-64, Bash, GNU coreutils and awk required. No Stage0 or Python at compile time.\n\n"
                    "Run: bash sutlac-bootstrap.sh . source.stc output\n\n"
                    "Bounded bootstrap grammar only. Output must not already exist. Not a sandbox or production release.\n")
                (bundle/"PROVENANCE.txt").write_text(
                    "source_sha="+os.environ.get("EXPECTED","unknown")+"\n"
                    "stage0_cc="+os.environ.get("CC","unknown")+"\n"
                    "stage0_mode="+mode+"\n"
                    "stage2_stage3_equal=true\n"
                    "scope=experimental-bootstrap\n"
                    "frozen_5x=false\n")
                manifest=[]
                for path in sorted(bundle.iterdir()):
                    manifest.append(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name)
                (bundle/"SHA256SUMS").write_text("\n".join(manifest)+"\n")
            print("BOOTSTRAP_DRIVER",mode,"3 pinned component rebuilds",cases,"native programs",rejects,"rejects exclusive race PASS",flush=True)
    print("PYTHON_FREE_DRIVER PASS; NATIVE_SINGLE_EXECUTABLE_DRIVER NOT_RUN",flush=True)
if __name__=="__main__":main()
