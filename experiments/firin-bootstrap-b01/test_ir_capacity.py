"""B01.5 exact policy boundary; no benchmark credit."""
import argparse
import pathlib
import subprocess
import tempfile

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('default',type=pathlib.Path)
    ap.add_argument('extended',type=pathlib.Path)
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        def compile_ir(exe,count,expect):
            assert count>=6 and count%2==0
            src=p/'in.stc';out=p/'out'
            src.write_text('let a=0\n'+'set a=1\n'*((count-6)//2)+'write64 a\nexit 0\n')
            out.unlink(missing_ok=True)
            q=subprocess.run([exe.resolve(),src,'-o',out,'--no-opt'],capture_output=True,timeout=120)
            if not expect:
                assert q.returncode==1 and b'IR limit' in q.stderr and not out.exists(),q.stderr
                return None
            assert q.returncode==0,q.stderr
            b=out.read_bytes()
            x=subprocess.run([out],capture_output=True,timeout=5)
            assert (x.returncode,x.stdout,x.stderr)==(0,(int(count>6)).to_bytes(8,'little'),b'')
            return b
        checks=0
        for n in (6,256,8192):
            assert compile_ir(args.default,n,True)==compile_ir(args.extended,n,True)
            checks+=2
        compile_ir(args.default,8194,False);checks+=1
        for n in (8194,16384,32768):
            compile_ir(args.extended,n,True);checks+=1
        compile_ir(args.extended,32770,False);checks+=1
        assert checks==11
        print('B01_IR_CAPACITY',checks,'PASS',flush=True)
if __name__=='__main__':main()
