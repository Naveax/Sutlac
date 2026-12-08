"""V107 exact effects, constant output, wrap arithmetic and native fallback."""
import os,pathlib,random,re,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
MASK=(1<<64)-1
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def build(path,old=False):
    src=R.parent/'firin-native-v106'/'firin_v106.c' if old else R/'firin_v107.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def cases():
    return {
      'empty':('exit 0\n',0,lambda v:(0,[])),
      'exit_wide':('exit 18446744073709551615\n',0,lambda v:(255,[])),
      'constant':('let a=7\nlet b=11\nlet c=a*b+3\nwrite64 c\nexit 0\n',0,lambda v:(0,[80])),
      'literals':('write64 7\nwrite64 18446744073709551615\nwrite64 7\nexit 0\n',0,lambda v:(0,[7,MASK,7])),
      'echo':('let a=input64\nwrite64 a\nexit 0\n',1,lambda v:(0,[v[0]])),
      'add':('let a=input64\nlet b=input64\nlet c=a+b\nwrite64 c\nexit 0\n',2,lambda v:(0,[(v[0]+v[1])&MASK])),
      'mul':('let a=input64\nlet b=input64\nlet c=a*b\nwrite64 c\nexit 0\n',2,lambda v:(0,[v[0]*v[1]&MASK])),
      'multi':('let a=input64\nlet b=input64\nlet c=a+b\nwrite64 a\nwrite64 c\nwrite64 7\nexit 0\n',2,lambda v:(0,[v[0],sum(v)&MASK,7])),
      'depth4':('let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet t=a+(b*(c^d))\nwrite64 t\nexit 0\n',4,lambda v:(0,[(v[0]+v[1]*(v[2]^v[3]))&MASK])),
      'exit_dynamic':('let a=input64\nexit a\n',1,lambda v:(v[0]&255,[])),
      'many':('let a=input64\nlet t=0\n'+('set t=(t+a)*19\n'*64)+'write64 t\nexit 0\n',1,lambda v:(0,[sum(pow(19,k,1<<64) for k in range(1,65))*v[0]&MASK])),
      'mutations':('let a=input64\nlet b=17\nset b=a+1\nset a=7\nset b=b*a\nwrite64 b\nwrite64 a\nexit 0\n',1,lambda v:(0,[(v[0]+1)*7&MASK,7])),
      'fallback_mod':('let a=input64\nlet b=input64\nlet c=a%b\nwrite64 c\nexit 0\n',2,lambda v:(0,[v[0]%v[1]]) if v[1] else (75,[])),
      'fallback_loop':('let a=input64\nlet i=0\nlet t=0\nwhile i<7\nset t=t+a\nset i=i+1\nend\nwrite64 t\nexit 0\n',1,lambda v:(0,[7*v[0]&MASK])),
      'fallback_depth':('let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet e=input64\nlet t=a+(b+(c+(d+e)))\nwrite64 t\nexit 0\n',5,lambda v:(0,[sum(v)&MASK])),
    }
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(107107);checks=compiled=accepted=frames=literal_count=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(compiler,label,opts):
            nonlocal compiled
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(src.read_text(),q.stderr);compiled+=1
            return ex,q.stderr
        for name,(text,argc,oracle) in cases().items():
            src.write_text(text);bins=[]
            for label,compiler,flags in [('ref',old,['--no-opt']),('old',old,['--adaptive-v106']),('new',cc,['--adaptive-v106','--startup-v107','--startup-v107-stats']),('default_old',old,[]),('default_new',cc,[]),('disabled',cc,['--startup-v107','--no-opt'])]:
                ex,log=comp(compiler,label,flags);bins.append(ex)
                if label=='new':
                    good=not name.startswith('fallback') and name!='many'
                    assert (b'accepted=1' in log)==good,(name,log)
                    if good:
                        m=re.search(rb'frame=(\d+) reads=(\d+) writes=(\d+) dynamic=(\d+) folded=(\d+) literals=(\d+) code=(\d+)',log)
                        assert m,log
                        f,reads,w,d,fold,l,c=map(int,m.groups());assert f==(8 if argc else 0) and reads==argc
                        assert ex.stat().st_size==176+c
                        accepted+=1;frames+=bool(f);literal_count+=l
                        if name=='literals':assert l==2 and w==3
            if name=='many':assert bins[1].read_bytes()==bins[2].read_bytes(),name
            assert bins[3].read_bytes()==bins[4].read_bytes()
            assert bins[0].read_bytes()==bins[5].read_bytes()
            values=[[0]*argc,[MASK]*argc,[1]*argc]+[[rng.getrandbits(64) for _ in range(argc)] for _ in range(64)] if argc else [[]]
            for v in values:
                status,words=oracle(v);expected=(status,pack(words),b'')
                for ex in bins:
                    q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==expected,(name,v,ex,q,expected)
                checks+=1
            for length in range(argc*8):
                data=bytes([17])*length
                for ex in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(74,b'',b''),(name,length,q)
                checks+=1
            if oracle([1]*argc)[1]:
                with open('/dev/full','wb',buffering=0) as full:
                    for ex in bins:
                        q=subprocess.run([ex],input=pack([1]*argc),stdout=full,stderr=subprocess.PIPE,timeout=5)
                        assert (q.returncode,q.stderr)==(74,b''),(name,q)
                checks+=1
        # Explicit SSA and timing must retain old bytes.
        src.write_text(cases()['add'][0])
        for flags in (['--ssa-native'],['--bench-kernel'],['--no-io-fast']):
            a,_=comp(old,'a',flags);b,log=comp(cc,'b',[*flags,'--startup-v107','--startup-v107-stats'])
            assert b'accepted=0' in log and a.read_bytes()==b.read_bytes(),(flags,log)
        print('V107_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'accepted',accepted,'frames',frames,'unique_literals',literal_count,flush=True)
if __name__=='__main__':main()
