"""B01.4c exact parent differential native workspace gate; full checkout required."""
import os,pathlib,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
C=ROOT/'experiments/firin-native-v116/firin_v116.c'
BASE='f8d22d50675180d1b62bd5fef395e21d85452a4c'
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
        cases.extend([
            ('let a=1\n'+'set a=a+1\n'*200+'write64 a\nexit 0\n',201),
            ('let a=3\nlet b=5\nlet c=7\nset a=(a*b)+(a*c)\nwrite64 a\nexit 0\n',36),
            ('array a[8]\nlet i=2\nlet x=5\nset a[i]=x\nset x=a[i]+a[i]\nwrite64 x\nexit 0\n',10),
        ])
        modes=(['--ssa-native'],['--ssa-reuse'],['--ssa-identity'],['--ssa-schedule'],
               ['--ssa-cost=generic'],['--alloc-v91'],['--sched-v92'],['--super-v95'],
               ['--auto-safe'],['--dump-allocation','--ssa-native'])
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
        assert checks==80
        print('B01_NATIVE_WORKSPACE_INTEGRATION',checks,'PASS',flush=True)
if __name__=='__main__':main()
