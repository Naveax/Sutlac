"""V109 portfolio: frozen V100 fixture differential and GF2 matrix oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v100'))
sys.path.insert(0,str(R.parent/'firin-native-v108'))
from fixtures import NAMES,fixture,words_for
from test_v108 import powers,oracle,source as gf2_source,MASK,FLAGS
def build(path,old=False):
    src=R.parent/'firin-native-v108'/'firin_v108.c' if old else R/'firin_v109.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(109109);checks=compiled=byte_equal=0;totals=[0]*10
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,flags,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V109_REPORT active=(\d+) explicit=(\d+) shift=(\d+) gf2_loops=(\d+) sparse_selectors=(\d+) affine_loops=(\d+) phase_loops=(\d+) chains=(\d+) direct=(\d+) scalar=(\d+) table=(\d+)',log)
            assert m,log
            return tuple(map(int,m.groups()))
        for name in NAMES:
            text=fixture(name);bins=[]
            for label,compiler,flags in [('ref',old,['--no-opt']),('old_default',old,[]),('default',cc,[]),('old_auto',old,['--auto-v99']),('new',cc,['--auto-v109','--auto-v109-stats']),('noopt',cc,['--auto-v109','--no-opt'])]:
                ex,log=comp(text,label,flags,compiler);bins.append(ex)
                if label=='new':
                    q=report(log);assert q[:5]==(1,0,0,0,0),(name,log)
                    if name=='cfg_backedge':assert q[7]==1,(name,log)
                    if name=='cfg_loop':assert q[5]==8,(name,log)
                    if name=='coupled_compact':assert q[5]==1,(name,log)
                    totals=[a+b for a,b in zip(totals,q[1:])]
            assert bins[1].read_bytes()==bins[2].read_bytes()
            assert bins[0].read_bytes()==bins[5].read_bytes()
            byte_equal+=2
            for n in (0,1,7,127,1024):
                data=pack(words_for(name,n,rng));results=[subprocess.run([x],input=data,capture_output=True,timeout=10) for x in bins]
                ref=results[0]
                for q in results[1:]:assert (q.returncode,q.stdout,q.stderr)==(ref.returncode,ref.stdout,ref.stderr),(name,n,q,ref)
                checks+=1
            data=pack(words_for(name,7,rng))[:-1]
            results=[subprocess.run([x],input=data,capture_output=True,timeout=10) for x in bins]
            ref=results[0]
            for q in results[1:]:assert (q.returncode,q.stdout,q.stderr)==(ref.returncode,ref.stdout,ref.stderr),(name,'short',q,ref)
            checks+=1
        for name,flags in [('ssa_dag_128',['--alloc-v91']),('cfg_backedge',['--chain-v103']),('cfg_loop',['--adaptive-v106']),('dual_same',['--fuse-v94']),('constant',['--startup-v107']),('coupled_compact',['--auto-v99'])]:
            text=fixture(name);a,_=comp(text,'old_explicit',flags,old);b,log=comp(text,'new_explicit',[*flags,'--auto-v109','--auto-v109-stats'])
            assert report(log)[:2]==(0,1) and a.read_bytes()==b.read_bytes(),(name,log)
            byte_equal+=1
        for flags in (['--no-opt'],['--no-reg-direct'],['--no-strength']):
            text=fixture('cfg_backedge');a,_=comp(text,'old_disabled',flags,old);b,log=comp(text,'new_disabled',[*flags,'--auto-v109','--auto-v109-stats'])
            assert report(log)[0]==0 and a.read_bytes()==b.read_bytes(),(flags,log);byte_equal+=1
        text=gf2_source();pows=powers()
        prev,_=comp(text,'gf2_old',['--gf2-v108'],old);ex,log=comp(text,'gf2_new',['--auto-v109','--auto-v109-stats'])
        assert report(log)[:5]==(1,0,1,1,1),log
        explicit,log=comp(text,'gf2_explicit',['--auto-v109','--gf2-v108','--auto-v109-stats'])
        assert report(log)[:5]==(0,1,1,1,0) and explicit.read_bytes()==prev.read_bytes(),log;byte_equal+=1
        ns=[0,1,8,32,127,256,257,1024,32749,1<<20,1<<40,1<<63,MASK-33,MASK-32,MASK-1,MASK]
        ns += [1<<k for k in range(64)]+[MASK^(1<<k) for k in range(64)]
        ns += [rng.getrandbits(64) for _ in range(64)]
        for n in ns:
            for i in (0,1,n,MASK):
                for x in (0,1,MASK,rng.getrandbits(64)):
                    data=pack((n,i,x));expected=pack((oracle(pows,max(0,n-i),x),max(n,i)))
                    for binary in (prev,ex):
                        q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(n,i,x,q,expected)
                    checks+=1
        for text in (gf2_source().replace('x,7','x,8'),gf2_source().replace('set i=i+1','write64 x\nset i=i+1')):
            ref,_=comp(text,'shift_ref',['--no-opt']);ex,log=comp(text,'shift_fallback',['--auto-v109','--auto-v109-stats'])
            assert report(log)[:5]==(1,0,1,0,0),log
            for n in (0,1,7,127):
                data=pack((n,0,rng.getrandbits(64)));a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        text='fn shl64(a,b)\nreturn a+b\nend\nlet a=input64\nlet b=input64\nwrite64 shl64(a,b)\nexit 0\n'
        ex,log=comp(text,'named_function',['--auto-v109','--auto-v109-stats']);assert report(log)[2]==0,log
        q=subprocess.run([ex],input=pack((7,11)),capture_output=True);assert (q.returncode,q.stdout,q.stderr)==(0,pack((18,)),b'');checks+=1
        print('V109_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'frozen_fixtures',len(NAMES),'portfolio_totals',totals,flush=True)
if __name__=='__main__':main()
