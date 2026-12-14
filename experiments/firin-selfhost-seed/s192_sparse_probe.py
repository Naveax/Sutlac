"""S192 test-only sparse-wide SIMD eligibility; exact S171 opcode."""
from pathlib import Path
import hashlib,struct,subprocess,os,tempfile,sys
from s178_sse2_probe import generate,full
ROOT=Path(__file__).resolve().parent
BASE="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
PINS={
"wide":("e4d63c78e53fd89d3a5b6ca5c9d1e5b0434aa2746808d4e3916114237f0d5342","0a7ac334613c95d5d44ff4c26949b3d63d9981da619badc090cde02161225364","c321e10c55f0a9fae2a18a4474eb5fef91f04422de36fd93dad78b18a362b2df","1449ca693091cea0df849f3295a0b3ba075b850b62951fe968074b08b1496e45"),
"adaptive":("612844d705e308c8e7ba0fa2c1b845642444331c7b40aae1a93e8be82ce4ef77","6ab58069a337669a6bb5ec1e6f52bd8de8d90ba561cead92a6419b7f967dbeca","7c1ae5f73b90bfd879a2cd4c1f8aecfe20934e3a6cca4f1857d11a7572b75a9d","11c4620d82a493963f1d907a44e9a71379d205b3ca11d75feb2d5300a9137775")}
def compact(z):
    assert z[0xdc:0xe9]==bytes.fromhex("4c89f048f7d84d85f6490f49c6")
    z[0xdc:0xe9]=bytes.fromhex("4c89f048f7d8490f48c6")+b"\x90"*3
def patch(mode):
    generate()
    b=Path("base.bin").read_bytes()
    assert len(b)==1296 and hashlib.sha256(b).hexdigest()==BASE
    assert b[0xf9:0x110].hex()=="488d77ff4821f7488d77ff4821f7488d77ff4821f77405"
    for i,name in enumerate(("u2","u4","l6","l7")):
        z=bytearray(b)
        if mode=="wide":
            if i==3:compact(z)
            else:
                c=(1,2,0)[i]
                code=b[0xf9:0xf9+7*c]
                if c:code+=bytes([0x74,0x115-(0xf9+len(code)+2)])
                z[0xf9:0x110]=code+b"\x90"*(23-len(code))
        else:
            n=(512,1024,2048,512)[i]
            assert z[0x10e:0x110]==bytes.fromhex("7405") and z[0x11a:0x11f]==b"\x90"*5
            z[0x10f]=0x11a-0x110
            z[0x11a]=0xe9
            struct.pack_into("<i",z,0x11b,1296-0x11f)
            # Existing size guards prove 256<=n<=32768 here.
            z.extend(bytes.fromhex("664181fc")+struct.pack("<H",n)+bytes.fromhex("0f86")+struct.pack("<i",0x3d0-(1296+12))+b"\xe9"+struct.pack("<i",0x1b1-(1296+17))+b"\x90"*7)
            for off in (0xa0,0x3bf,0x3cb):
                assert z[off]==0xe9
                struct.pack_into("<i",z,off+1,len(z)-off-5)
            if i==3:compact(z)
        assert len(z)==(1296 if mode=="wide" else 1320)
        assert hashlib.sha256(z).hexdigest()==PINS[mode][i]
        Path(name+".bin").write_bytes(z)
        print("S192_PIN",mode,name,len(z),PINS[mode][i],flush=True)
def main():
    mode=sys.argv[1];assert mode in PINS
    cc=os.environ["CC"];assert cc in ("gcc","clang")
    cwd=Path.cwd();aff=os.sched_getaffinity(0)
    try:
        os.sched_setaffinity(0,{min(aff)})
        with tempfile.TemporaryDirectory(prefix="s192-") as d:
            os.chdir(d);patch(mode)
            subprocess.run([cc,"-O3","-Wall","-Wextra","-Werror","-march=x86-64",ROOT/"s192_sparse_probe.c","wrap.S","-o","probe"],check=True)
            subprocess.run(["./probe"],check=True,timeout=180)
            full()
    finally:os.chdir(cwd);os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
