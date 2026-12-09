"""B01.4b exact parent differential SSA gate; full checkout required."""
import os,pathlib,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
C=ROOT/'experiments/firin-native-v116/firin_v116.c'
BASE='a139d354c3b08b774d9041fc2ddf273d9a552002'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        old=p/'old.c'
        old.write_bytes(subprocess.check_output(['git','show',BASE+':'+str(C.relative_to(ROOT))],cwd=ROOT))
        for source,out in ((old,p/'old'),(C,p/'new')):
            subprocess.run([os.getenv('CC','gcc'),*FLAGS,'-I',C.parent,source,'-o',out],check=True,timeout=120)
        cases=[
            ('let a=0\nif a==0\nset a=7\nelse\nset a=9\nend\nwrite64 a\nexit 0\n',7),
            ('let a=0\nwhile a<5\nset a=a+1\nif a==3\ncontinue\nend\nif a==4\nbreak\nend\nend\nwrite64 a\nexit 0\n',4),
            ('let a=0\n'+'if a==0\nset a=1\nend\n'*200+'write64 a\nexit 0\n',1),
            ('fn f(a)\nif a==0\nreturn 1\nelse\nreturn a+2\nend\nend\nlet x=f(7)\nwrite64 x\nexit 0\n',9),
            ('let a=0\nwrite64 a\nexit 0\n',0),
        ]
        modes=(['--dump-ssa'],['--dump-liveness'],['--dump-allocation'],['--no-opt','--dump-allocation'],['--auto-v99','--dump-allocation'])
        checks=0
        for flags in modes:
            for text,want in cases:
                src=p/'case.stc';src.write_text(text)
                a,b=p/'a',p/'b'
                for out in (a,b):out.unlink(missing_ok=True)
                x=subprocess.run([p/'old',src,'-o',a,*flags],capture_output=True,timeout=60)
                y=subprocess.run([p/'new',src,'-o',b,*flags],capture_output=True,timeout=60)
                assert x.returncode==y.returncode==0,(flags,x.stderr,y.stderr)
                assert x.stderr==y.stderr and a.read_bytes()==b.read_bytes(),flags
                for out in (a,b):
                    got=subprocess.run([out],capture_output=True,timeout=5)
                    assert (got.returncode,got.stdout,got.stderr)==(0,want.to_bytes(8,'little'),b'')
                checks+=1
        assert checks==25
        print('B01_SSA_INTEGRATION',checks,'PASS',flush=True)
if __name__=='__main__':main()
