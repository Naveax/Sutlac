"""Reconstruct the exact S171 fallback and independently assemble S195."""
from pathlib import Path
import hashlib,os,re,subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    cc=os.environ["CC"];assert cc in ("gcc","clang")
    check=os.environ["CHECK"];assert check in ("release","ubsan")
    affinity=os.sched_getaffinity(0);cwd=Path.cwd()
    try:
        os.sched_setaffinity(0,{min(affinity)})
        with tempfile.TemporaryDirectory(prefix="s195-") as td:
            os.chdir(td)
            src=(ROOT/"emit_bootstrap_xorprog_shortexit.stc").read_bytes()
            m=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",src);assert len(m)==1
            base=b"".join(int(l.split()[1]).to_bytes(8,"little") for l in m[0].splitlines())
            assert len(base)==1296 and sha(base)=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
            Path("base.bin").write_bytes(base)
            subprocess.run(["gcc","-c",ROOT/"s195_split.S","-o","split.o"],check=True)
            subprocess.run(["objcopy","-O","binary","-j",".text","split.o","split.bin"],check=True)
            b=Path("split.bin").read_bytes();assert len(b)==1856 and b[560:]==base
            assert sha(b)=="af1256259c2e9b9909286d9ea58946662ae07ccb14b70cd79d8ecb476b8d50b9"
            assert "There are no relocations" in subprocess.check_output(["readelf","-r","split.o"],text=True)
            print("S195_PIN",len(b),sha(b),flush=True)
            subprocess.run([sys.executable,ROOT/"s195_gen_abi.py"],check=True)
            flags=[cc,"-D_GNU_SOURCE","-O3","-Wall","-Wextra","-Werror","-march=x86-64","-shared","-fPIC"]
            if check=="ubsan":flags+=["-fsanitize=undefined","-fsanitize-undefined-trap-on-error"]
            subprocess.run(flags+[ROOT/"s195_probe.c",ROOT/"s195_wrap.S","abi.S","-o","probe.so"],check=True)
            subprocess.run([sys.executable,ROOT/"s195_probe_test.py",Path("probe.so").resolve()],check=True,timeout=180)
    finally:
        os.chdir(cwd);os.sched_setaffinity(0,affinity)
if __name__=="__main__":main()
