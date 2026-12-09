"""B01 native integration gate; requires full checkout including pinned parent."""
import os,pathlib,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
C=ROOT/'experiments/firin-native-v116/firin_v116.c'
BASE='e33cbd57bbe1148706eb1c00cd0e5e4a1c319b5c'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
LIMIT=16*1024*1024
def main():
    cc=os.getenv('CC','gcc')
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);oldsrc=p/'old.c'
        oldsrc.write_bytes(subprocess.check_output(['git','show',BASE+':'+str(C.relative_to(ROOT))],cwd=ROOT))
        for source,exe in ((oldsrc,p/'old'),(C,p/'new')):
            subprocess.run([cc,*FLAGS,'-I',C.parent,source,'-o',exe],check=True)
        program=b'let a=input64\nwrite64 a\nexit 0\n'
        def compile_case(exe,data,flags=()):
            src=p/'case.stc';out=p/'case';src.write_bytes(data);out.unlink(missing_ok=True)
            q=subprocess.run([exe,src,'-o',out,*flags],capture_output=True,timeout=60)
            return q,out.read_bytes() if out.exists() else None
        checks=0
        for flags in ([],['--no-opt'],['--auto-v109','--startup-v107']):
            old,expected=compile_case(p/'old',program,flags)
            assert old.returncode==0 and expected
            for n in (len(program),4096,4097,65536,65537,1048576,LIMIT):
                data=b' '*(n-len(program))+program
                q,binary=compile_case(p/'new',data,flags)
                assert q.returncode==0 and binary==expected,(n,flags,q.stderr)
                checks+=1
        for data,error in ((b' '*(LIMIT+1),b'input limit or read error'),
                           (program+b'\0',b'NUL source'),
                           (b'',b'expected final exit')):
            q,out=compile_case(p/'new',data)
            assert q.returncode==1 and error in q.stderr and out is None,(q,out)
            checks+=1
        assert checks==24
        print('B01_SOURCE_INTEGRATION',checks,'PASS',flush=True)
if __name__=='__main__':main()
