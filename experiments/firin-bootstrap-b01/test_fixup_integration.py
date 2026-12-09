"""B01.4d3 differential native fixup workspace gate, full repository checkout required."""
import os,pathlib,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
C=ROOT/'experiments/firin-native-v116/firin_v116.c'
BASE='230d17f0730a20fa94ae17aa48540d0b935b33f7'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        old=p/'old.c';old.write_bytes(subprocess.check_output(['git','show',BASE+':'+str(C.relative_to(ROOT))],cwd=ROOT))
        for source,out in ((old,p/'old'),(C,p/'new')):
            subprocess.run([os.getenv('CC','gcc'),*FLAGS,'-I',C.parent,source,'-o',out],check=True,timeout=120)
        def comp(exe,text,flags,label):
            src=p/'case.stc';src.write_text(text);out=p/label;out.unlink(missing_ok=True)
            q=subprocess.run([exe,src,'-o',out,*flags],capture_output=True,timeout=120)
            return q,out
        cases=[
            ('let a=1\nwrite64 a\nexit 0\n',1),
            ('let a=0\n'+'set a=a+1\n'*300+'write64 a\nexit 0\n',300),
            ('let a=0\nwhile a<5\nset a=a+1\nif a==3\ncontinue\nend\nif a==4\nbreak\nend\nend\nwrite64 a\nexit 0\n',4),
            ('fn f(a)\n'+'set a=a+1\n'*300+'return a\nend\nlet x=f(7)\nwrite64 x\nexit 0\n',307),
            ('fn f(a)\nreturn a+1\nend\nfn g(a)\nreturn f(a)*2\nend\nlet x=g(7)\nwrite64 x\nexit 0\n',16),
            ('let a=0\n'+'set a=1\n'*4093+'write64 a\nexit 0\n',1),
        ]
        cases.extend([
            ('fn f(a)\nif a==0\nreturn 5\nelse\nreturn a+2\nend\nend\nfn g(a)\nreturn f(a)+f(0)\nend\nlet x=g(7)\nwrite64 x\nexit 0\n',14),
            ('let a=0\n'+'if a==0\nset a=1\nelse\nset a=0\nend\n'*300+'write64 a\nexit 0\n',0),
        ])
        checks=0
        for flags in (['--no-opt'],[],['--auto-v109','--startup-v107'],['--no-inline','--no-const-call']):
            for text,want in cases:
                a,ae=comp(p/'old',text,flags,'a');b,be=comp(p/'new',text,flags,'b')
                assert a.returncode==b.returncode==0,(a.stderr,b.stderr)
                assert ae.read_bytes()==be.read_bytes(),flags
                for exe in (ae,be):
                    got=subprocess.run([exe],capture_output=True,timeout=10)
                    assert (got.returncode,got.stdout,got.stderr)==(0,want.to_bytes(8,'little'),b'')
                checks+=1
        for exe in (p/'old',p/'new'):
            q,out=comp(exe,'let a=0\n'+'set a=1\n'*4094+'write64 a\nexit 0\n',['--no-opt'],'bad')
            assert q.returncode==1 and b'IR limit' in q.stderr and not out.exists(),q
            checks+=1
        assert checks==34
        print('B01_FIXUP_INTEGRATION',checks,'PASS',flush=True)
if __name__=='__main__':main()
