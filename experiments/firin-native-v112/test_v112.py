"""Native PCLMUL gate, forced missing-feature path, matrix oracle, assembler byte identity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v109'))
from test_v109 import powers,oracle,gf2_source,MASK,FLAGS,fixture
def build(path,old=False):
    src=R.parent/'firin-native-v111'/'firin_v111.c' if old else R/'firin_v112.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(112112);pows=powers();checks=compiled=byte_equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        obj=p/'template.o';raw=p/'template.bin'
        subprocess.run(['as','--64',R/'compose.S','-o',obj],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',obj,raw],check=True)
        text=(R/'firin_v112.c').read_text()
        m=re.search(r'v112_compose_code\[\]=\{([^}]+)\}',text);assert m
        assert raw.read_bytes()==bytes(int(x,16) for x in m.group(1).split(',')) and raw.stat().st_size==203
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V112_REPORT paths=(\d+) bytes=(\d+) masked=(\d+) threshold=8',log);assert m,log
            return tuple(map(int,m.groups()))
        # Vary register assignment to exercise preservation of RBX and
        # other live locals through CPUID and the generated template.
        for pad in (0,4,6):
            text=''.join(f'let p{i}=input64\n' for i in range(pad))+gf2_source()
            if pad:text=text.replace('write64 x\n',''.join(f'write64 p{i}\n' for i in range(pad))+'write64 x\n')
            base,_=comp(text,'base',['--auto-v109'],old);bins=[base]
            for mode,mask in (('','0'),('-mask','1')):
                ex,log=comp(text,'new'+mask,['--gf2-pclmul-v112'+mode,'--gf2-pclmul-v112-stats'])
                paths,bs,masked=report(log);assert paths==1 and 203<bs<=512 and masked==int(mask),log;bins.append(ex)
            ns={0,1,8,32,255,256,257,1024,32749,1<<20,1<<40,MASK-33,MASK-32,MASK-1,MASK,0x5555555555555555,0xf0f0f0f0f0f0f0f0}
            ns.update(1<<i for i in range(64));ns.update(MASK^(1<<i) for i in range(64))
            ns.update((1<<k)-1 for k in range(1,65));ns.update(rng.getrandbits(64) for _ in range(64))
            for n in sorted(ns):
                for i in (0,1,n,MASK):
                    for x in (0,1,MASK,rng.getrandbits(64)):
                        prefix=tuple(rng.getrandbits(64) for _ in range(pad))
                        data=pack((*prefix,n,i,x));expected=pack((*prefix,oracle(pows,max(0,n-i),x),max(n,i)))
                        for ex in bins:
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(pad,n,i,x,ex,q,expected)
                        checks+=1
            for ex in bins:
                for k in range((pad+3)*8):
                    q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                    checks+=1
        for text in (gf2_source().replace('x,7','x,8'),gf2_source().replace('set i=i+1','write64 x\nset i=i+1')):
            ref,_=comp(text,'ref',['--no-opt'],old);ex,log=comp(text,'fallback',['--gf2-pclmul-v112','--gf2-pclmul-v112-stats'])
            assert report(log)==(0,0,0),log
            for n in (0,1,7,127):
                data=pack((n,0,rng.getrandbits(64)));a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        text=gf2_source()
        for flags in ([],['--auto-v109'],['--gf2-v108'],['--no-opt'],['--gf2-window-v111=4']):
            a,_=comp(text,'old_explicit',flags,old);b,_=comp(text,'new_explicit',flags);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        for flags in (['--no-opt'],['--gf2-v108']):
            a,_=comp(text,'old_disabled',flags,old);b,log=comp(text,'new_disabled',[*flags,'--gf2-pclmul-v112','--gf2-pclmul-v112-stats'])
            assert report(log)==(0,0,0) and a.read_bytes()==b.read_bytes();byte_equal+=1
        for name in ('cfg_backedge','coupled_compact','dual_same','constant'):
            text=fixture(name);a,_=comp(text,'old_auto',['--auto-v109'],old);b,_=comp(text,'new_auto',['--gf2-pclmul-v112']);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        hw='pclmulqdq' in pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0].split()
        print('V112_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'template',203,'host_pclmul',int(hw),flush=True)
if __name__=='__main__':main()
