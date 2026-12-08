"""V99 focused portfolio differential plus byte-identical V98 default/ablation."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v90'))
from fixtures import NAMES,fixture,words_for,sizes
MASK=(1<<64)-1
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def build(path,old=False):
    source=R.parent/'firin-native-v98'/'firin_v98.c' if old else R/'firin_v99.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,source,'-o',path],check=True)
def custom(kind):
    if kind in ('dual_same','dual_different','dual_adjacent'):
        same=kind!='dual_different';adj=kind=='dual_adjacent';other='a' if same else 'b'
        s='array a[2048]\n'+('' if same else 'array b[2048]\n')+'let n=input64\nlet x=input64\nlet y=input64\nlet i=0\nlet t=7\nlet u=11\n'
        s+='while i<2048\nset a[i]=((i*i)^x)+y\n'
        if not same:s+='set b[i]=((i*i)^y)+x\n'
        s+='set i=i+1\nend\nset i=0\nwhile i<n\nset t=t+a[i]\n'
        if adj:s+='set i=i+1\nend\nset i=0\nwhile i<n\n'
        s+=f'set u=u^{other}[i]\nset i=i+1\nend\nset t=t^u\nwrite64 t\nexit 0\n'
        return s,3
    if kind in ('cfg_loop','cfg_join','cfg_backedge','cfg_trap'):
        s='let n=input64\nlet a=input64\nlet i=0\nlet b=3\nlet t=7\n'
        for _ in range(8):
            if kind=='cfg_join':s+='if a<10\nset b=3\nelse\nset b=3\nend\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
            else:
                s+='set i=0\nwhile i<n\nif b==3\nset t=t+a\nelse\nset t=t%0\nend\n' if kind=='cfg_trap' else 'set i=0\nwhile i<n\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
                if kind=='cfg_backedge':s+='set b=4\n'
                s+='set i=i+1\nend\n'
        return s+'write64 t\nexit 0\n',2
    if kind in ('ipa_projection','ipa_constant','ipa_trap'):
        fn={'ipa_projection':'let c=a*b\nreturn (a+b)-b\n','ipa_constant':'let c=a*b\nreturn 9\n','ipa_trap':'let c=a%b\nreturn a\n'}[kind]
        s='fn f(a,b)\n'+fn+'end\nlet a=input64\nlet b=input64\nlet t=0\n'
        for _ in range(64):s+='set t=f(a+1,b)\nset a=a+t\n'
        return s+'write64 t\nexit 0\n',2
    raise ValueError(kind)
CUSTOM=('dual_same','dual_different','dual_adjacent','cfg_loop','cfg_join','cfg_backedge','cfg_trap','ipa_projection','ipa_constant','ipa_trap')
def case_source(name):
    return custom(name)[0] if name in CUSTOM else fixture(name)
def case_words(name,rng,bench=False):
    if name in CUSTOM:
        count=custom(name)[1]
        if name.startswith('dual'):ns=(0,127,2048,2049) if not bench else (7,127,2048)
        elif name.startswith('cfg'):ns=(0,1,127,1024)
        else:ns=(0,1,MASK,17)
        out=[]
        for n in ns:
            v=[n]+[rng.getrandbits(64) for _ in range(count-1)]
            if name=='ipa_trap' and not bench and n==0:v[1]=0
            out.append(v)
        return out
    if bench:
        ns=sizes(name)[2][-3:]
    else:ns=(0,1,7,127)
    return [words_for(name,n,rng) for n in ns]
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(99099);checks=compiled=byte_equal=0;totals=[0]*6
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(compiler,label,flags):
            nonlocal compiled
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(label,q.stderr,src.read_text())
            compiled+=1
            return ex,q.stderr
        for name in (*NAMES,*CUSTOM):
            src.write_text(case_source(name));bins=[]
            for label,compiler,flags in [('ref',cc,['--no-opt']),('old_default',old,[]),('default',cc,[]),('old_auto',old,['--auto-v89']),('new_auto',cc,['--auto-v99','--auto-v99-stats']),('disabled',cc,['--auto-v99','--no-opt'])]:
                ex,log=compile_one(compiler,label,flags);bins.append(ex)
                if label=='new_auto':
                    m=re.search(rb'V99_PIPELINE alloc_tried=(\d+) alloc_accepted=(\d+) cfg_removed=(\d+) fusions=(\d+) ipa_rewritten=(\d+) ipa_direct=(\d+)',log)
                    assert m,log
                    counts=list(map(int,m.groups()));totals=[a+b for a,b in zip(totals,counts)]
                    if name=='dual_same':assert counts[3]>0,(name,log)
                    if name in ('dual_different','dual_adjacent'):assert not counts[3],(name,log)
                    if name=='cfg_loop':assert counts[2]>0,(name,log)
                    if name in ('cfg_join','cfg_backedge'):assert not counts[2],(name,log)
                    if name=='ipa_projection':assert counts[4]>0,(name,log)
                    if name in ('ipa_constant','ipa_trap'):assert not counts[4],(name,log)
            assert bins[1].read_bytes()==bins[2].read_bytes(),name
            assert bins[0].read_bytes()==bins[5].read_bytes(),name
            byte_equal+=2
            for v in case_words(name,rng):
                data=pack(v);results=[subprocess.run([x],input=data,capture_output=True,timeout=10) for x in bins]
                ref=results[0]
                for q in results[1:]:assert (q.returncode,q.stdout,q.stderr)==(ref.returncode,ref.stdout,ref.stderr),(name,v,q,ref)
                checks+=1
            if case_words(name,rng)[0]:
                data=pack(case_words(name,rng)[0])[:-1]
                results=[subprocess.run([x],input=data,capture_output=True,timeout=10) for x in bins]
                ref=results[0]
                for q in results[1:]:assert (q.returncode,q.stdout,q.stderr)==(ref.returncode,ref.stdout,ref.stderr),(name,'short',q,ref)
                checks+=1
        for name,flags in [('ssa_dag_128',['--alloc-v91','--sched-v92']),('identity_factor',['--super-v95']),('dual_same',['--fuse-v94']),('cfg_join',['--cfg-v96']),('ipa_constant',['--ipa-v97']),('lea17',['--eq-v98'])]:
            src.write_text(case_source(name));a,_=compile_one(old,'explicit_old',flags);b,_=compile_one(cc,'explicit_new',flags)
            assert a.read_bytes()==b.read_bytes(),(name,flags)
            byte_equal+=1
        assert totals[0] and totals[2] and totals[3] and totals[4],totals
        print('V99_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'alloc_tried',totals[0],'alloc_accepted',totals[1],'cfg_removed',totals[2],'fusions',totals[3],'ipa_rewritten',totals[4],'ipa_direct',totals[5],flush=True)
if __name__=='__main__':main()
