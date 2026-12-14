"""S203 exact assembly, table and ABI diagnostic; also used by S204."""
import hashlib,os,subprocess,sys,tempfile
from pathlib import Path
from s200_gen import generate
from s202_gen import compact3
ROOT=Path(__file__).resolve().parent
SPECS=(
 ("tab44","s200_jump.S",4,"",1049192,"d961521fa8667a5056d6952c41051a204a0d20432f348ebde868fdda841eacbf","map44.bin"),
 ("skip44","s202_jump.S",4,",--defsym,COMPACT=0,--defsym,SKIP=1",1049232,"a3ef40a1350eba66270c1181b34c38fa339da18a24bc63d2bd34c588cb02cd81","map44.bin"),
 ("compact34","s202_jump.S",3,",--defsym,COMPACT=1,--defsym,SKIP=0",631424,"17c901f1dcdc2732bc204a505690af3be48e50fb77df80d79580ceb187d47127","map34c.bin"),
 ("skip34","s202_jump.S",3,",--defsym,COMPACT=1,--defsym,SKIP=1",631448,"c680164a4abeca7c38cbe15219be1dfa787d89d81f05edda91f85e5d9486d258","map34c.bin"),
 ("swar44","s203_jump.S",4,",--defsym,SPARSE=0",1049248,"e4c760af3204aa42b67d63bb980ed22a5d5322ae00c0b4ad2d7da6dd6f86a655","map44.bin"),
 ("guard44","s203_jump.S",4,",--defsym,SPARSE=1",1049304,"80330b40201b1504a74c61b092b34a4a59ae7021d62046f53d6d6dfe74d12ea9","map44.bin"),
)
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare():
 for name,data,pin in (
  ("map44.bin",generate(4,4),"04c22a14b7389e4682a59f667996d58e4984d44bf53a13874d35af7273012449"),
  ("map34c.bin",compact3(),"d32a09dc4bb10ed25588f62bcbacbcbc7bc7d063ed7855904cedf3c9c454720c")):
  assert sha(data)==pin;Path(name).write_bytes(data)
 for name,src,w,extra,size,pin,table in SPECS:
  obj=name+".o";out=name+".bin"
  subprocess.run(["gcc","-c",f"-Wa,--defsym,WIDTH={w},--defsym,BITS=4"+extra,ROOT/src,"-o",obj],check=True)
  subprocess.run(["objcopy","-O","binary","-j",".text",obj,out],check=True)
  b=Path(out).read_bytes()
  assert len(b)==size and sha(b)==pin and b.endswith(Path(table).read_bytes())
  assert "There are no relocations" in subprocess.check_output(["readelf","-r",obj],text=True)
  print("S203_PIN",name,size,pin,flush=True)
def main():
 cc=os.environ["CC"];check=os.environ["CHECK"]
 assert cc in ("gcc","clang") and check in ("release","ubsan")
 aff=os.sched_getaffinity(0);cwd=Path.cwd()
 try:
  os.sched_setaffinity(0,{min(aff)})
  with tempfile.TemporaryDirectory(prefix="s203-") as td:
   os.chdir(td);prepare()
   subprocess.run([sys.executable,ROOT/"s203_gen_abi.py"],check=True)
   flags=[cc,"-D_GNU_SOURCE","-O3","-Wall","-Wextra","-Werror","-march=x86-64","-shared","-fPIC"]
   if check=="ubsan":flags+=["-fsanitize=undefined","-fsanitize-undefined-trap-on-error"]
   subprocess.run(flags+[ROOT/"s203_probe.c",ROOT/"s203_wrap.S","abi.S","-o","probe.so"],check=True)
   subprocess.run([sys.executable,ROOT/"s203_test.py",Path("probe.so").resolve()],check=True,timeout=180)
 finally:
  os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
