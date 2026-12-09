"""V96 executable-edge constant propagation differential tests."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v95'))
import test_v95,test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v96.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(kind,repeat=1,timed=False):
    src='let a=input64\nlet n=input64\nlet b=0\nlet t=7\nlet i=0\n'
    for _ in range(repeat):
        if kind=='same_join':
            src+='if a<10\nset b=3\nelse\nset b=3\nend\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
        elif kind=='different_join':
            src+='if a<10\nset b=3\nelse\nset b=4\nend\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
        elif kind=='dead_trap':
            src+='set b=0\nif b==1\nset t=t%b\nelse\nset t=t+a\nend\n'
        elif kind=='live_trap':
            src+='set b=0\nif a<10\nset t=t%b\nelse\nset t=t+a\nend\n'
        elif kind=='backedge':
            src+='set i=0\nset b=0\nwhile i<n\nif b==0\nset t=t+a\nelse\nset t=t*3\nend\nset b=1\nset i=i+1\nend\n'
        elif kind=='loop_invariant':
            src+='set i=0\nset b=3\nwhile i<n\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\nset i=i+1\nend\n'
        elif kind=='zero_trip':
            src+='set i=1\nset b=0\nwhile i<b\nset t=t%b\nset i=i+1\nend\nset t=t+a\n'
        elif kind=='effects':
            src+='set b=0\nif b==1\nwrite64 a\nelse\nset t=t+a\nend\nwrite64 t\n'
        else:raise ValueError(kind)
    return src+'write64 t\nexit 0\n'
KINDS=('same_join','different_join','dead_trap','live_trap','backedge','loop_invariant','zero_trip','effects')
def main():
    test_v95.main()
    rng=random.Random(96096);checks=compiled=branches=dead=removed=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(source,label,q.stderr)
            return ex,q.stderr
        for kind in KINDS:
            for repeat in (1,8,32):
                for timed in (False,True):
                    if timed and kind=='effects':continue
                    extra=['--bench-kernel'] if timed else []
                    source=fixture(kind,repeat,timed);bins=[]
                    for label,opts in [('ref',['--no-opt']),('old',[]),('new',['--cfg-v96','--cfg-v96-stats']),('ssa',['--cfg-v96','--alloc-v91','--cfg-v96-stats'])]:
                        ex,log=compile_one(source,label,[*opts,*extra]);bins.append(ex);compiled+=1
                        if label in ('new','ssa'):
                            m=re.search(rb'V96_CFG accepted=1 blocks=(\d+) reachable=(\d+) dead=(\d+) branches=(\d+) loads=(\d+) removed=(\d+) updates=(\d+)',log)
                            assert m,(kind,log)
                            b,l,dd,br,ld,rm,u=map(int,m.groups());assert b==l+dd
                            if kind in ('same_join','dead_trap','loop_invariant','zero_trip','effects'):assert br>0,(kind,log)
                            if kind in ('different_join','backedge','live_trap'):assert br==0,(kind,log)
                            branches+=br;dead+=dd;removed+=rm
                    words=[(a,n) for a in (0,1,9,10,11,MASK) for n in (0,1,2,9)]
                    words.extend((rng.getrandbits(64),rng.randrange(40)) for _ in range(8))
                    for a,n in words:
                        data=struct.pack('<2Q',a,n)
                        results=[subprocess.run([ex],input=data,capture_output=True,timeout=5) for ex in bins]
                        ref=results[0]
                        for q in results[1:]:
                            assert (q.returncode,q.stdout[:8] if timed else q.stdout,q.stderr,len(q.stdout))==(ref.returncode,ref.stdout[:8] if timed else ref.stdout,ref.stderr,len(ref.stdout)),(kind,repeat,a,n,q,ref)
                        checks+=1
                    for ex in bins:
                        q=subprocess.run([ex],input=b'x'*15,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                    checks+=1
        # Known infinite-loop branch: retain original IR (no execution).
        source='let a=0\nwhile a==0\nset a=0\nend\nexit 0\n'
        _,log=compile_one(source,'inf',['--cfg-v96','--cfg-v96-stats'])
        assert b'accepted=0 reason=unreachable_exit' in log,log
        print('V96_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'folded branches',branches,'dead blocks',dead,'removed IR',removed,flush=True)
if __name__=='__main__':main()
