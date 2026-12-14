"""S199 exact embedded coefficient/opcode proof and independent matrix oracle."""
import hashlib,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
 cc=os.environ["CC"];check=os.environ["CHECK"]
 assert cc in ("gcc","clang") and check in ("release","ubsan")
 aff=os.sched_getaffinity(0);cwd=Path.cwd()
 try:
  os.sched_setaffinity(0,{min(aff)})
  with tempfile.TemporaryDirectory(prefix="s199-") as td:
   os.chdir(td)
   subprocess.run([sys.executable,ROOT/"s199_gen.py"],check=True)
   for w,pin in ((2,"53674b0767bbcf951b6bf0452001afc93142ef944ade0f024ff07ff6c7a6cace"),(4,"763552dbf8708c2b50568a2d5253464b06e80e3946a9283bc1417225438c68f8")):
    assert hashlib.sha256(Path(f"coeff{w}.bin").read_bytes()).hexdigest()==pin
   for name,w,u,m,size,pin in (
    ("w2",2,1,1,2424,"affb11c3f268310d749468b1c4842647e65ae80542522c092e8d9f8417167fc9"),
    ("w4",4,1,1,4480,"edd67142a57ed7256f22a7705bf99d8622539d6927a22d07c144cef1f5639cbb"),
    ("w4u4",4,4,1,4616,"ff1ea502f349475a786ab457c2626c2912360e92dc334504694f051d6d47fbc6"),
    ("w4branch",4,1,0,4480,"a050632f29d30b978f51f8b16c0d681b8bf9d98c5f0c649a1bbbcbe62b073ed5")):
    obj=name+".o";out=name+".bin"
    subprocess.run(["gcc","-c",f"-Wa,--defsym,WIDTH={w},--defsym,UNROLL={u},--defsym,MASKED={m}",ROOT/"s199_jump.S","-o",obj],check=True)
    subprocess.run(["objcopy","-O","binary","-j",".text",obj,out],check=True)
    b=Path(out).read_bytes()
    assert len(b)==size and hashlib.sha256(b).hexdigest()==pin and b.endswith(Path(f"coeff{w}.bin").read_bytes())
    assert "There are no relocations" in subprocess.check_output(["readelf","-r",obj],text=True)
    print("S199_PIN",name,size,pin,flush=True)
   subprocess.run([sys.executable,ROOT/"s199_gen_abi.py"],check=True)
   flags=[cc,"-D_GNU_SOURCE","-O3","-Wall","-Wextra","-Werror","-march=x86-64","-shared","-fPIC"]
   if check=="ubsan":flags+=["-fsanitize=undefined","-fsanitize-undefined-trap-on-error"]
   subprocess.run(flags+[ROOT/"s199_probe.c",ROOT/"s199_wrap.S","abi.S","-o","probe.so"],check=True)
   subprocess.run([sys.executable,ROOT/"s199_test.py",Path("probe.so").resolve()],check=True,timeout=180)
 finally:
  os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
