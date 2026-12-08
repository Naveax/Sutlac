"""V97 interprocedural summaries: differential and independent wrapping oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v96'))
import test_v96,test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v97.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
FUN={
'branch_equal':('fn f(a,b)\nif a<10\nreturn (a+b)+7\nelse\nreturn (b+a)+7\nend\nend\n',1),
'branch_different':('fn f(a,b)\nif a<10\nreturn a+b\nelse\nreturn a-b\nend\nend\n',0),
'constant':('fn f(a,b)\nlet c=a*b\nif a<10\nreturn 9\nelse\nreturn (b-b)+9\nend\nend\n',1),
'projection':('fn f(a,b)\nlet c=a*b\nreturn (a+b)-b\nend\n',1),
'chain':('fn g(a,b)\nlet c=a+b\nreturn c+c+7\nend\nfn f(a,b)\nlet c=g(a,b)\nreturn g(c,b)-b\nend\n',2),
'nonlinear':('fn f(a,b)\nreturn a*b\nend\n',0),
'trap':('fn f(a,b)\nlet c=a%b\nreturn a\nend\n',0),
'dead_trap':('fn f(a,b)\nif 0==1\nreturn a%0\nelse\nreturn a+7\nend\nend\n',1),
'loop':('fn f(a,b)\nlet i=0\nwhile i<b\nset i=i+1\nend\nreturn a\nend\n',0),
'dead_loop':('fn f(a,b)\nlet i=0\nwhile 1<0\nset i=i+1\nend\nreturn a\nend\n',1),
'mod_one':('fn f(a,b)\nreturn a%1+b\nend\n',1),
}
def fixture(kind,repeat=1,complex_args=False,trap_arg=False):
    s=FUN[kind][0]+'let a=input64\nlet b=input64\nlet t=0\n'
    for _ in range(repeat):
        arg='a%b' if trap_arg else 'a+1' if complex_args else 'a'
        s+=f'set t=f({arg},b)\nset a=t+a\n'
    return s+'write64 t\nexit 0\n'
def oracle(kind,a,b,repeat,complex_args=False,trap_arg=False):
    for _ in range(repeat):
        if trap_arg and not b:return 75,b'',b''
        x=a%b if trap_arg else (a+1)&MASK if complex_args else a
        if kind=='branch_equal':t=x+b+7
        elif kind=='branch_different':t=x+b if x<10 else x-b
        elif kind=='constant':t=9
        elif kind=='projection' or kind in ('loop','dead_loop'):t=x
        elif kind=='chain':t=4*x+5*b+21
        elif kind=='nonlinear':t=x*b
        elif kind=='trap':
            if not b:return 75,b'',b''
            t=x
        elif kind=='dead_trap':t=x+7
        elif kind=='mod_one':t=b
        else:raise ValueError(kind)
        t&=MASK;a=(a+t)&MASK
    return 0,struct.pack('<Q',t),b''
def main():
    test_v96.main()
    rng=random.Random(97097);checks=compiled=proved=rewritten=direct=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(source,label,q.stderr)
            return ex,q.stderr
        for kind,(_,expected_proved) in FUN.items():
            for repeat in (1,8,32):
                for complex_args in (False,True):
                    for trap_arg in (False,True) if kind in ('constant','projection') and repeat==1 else (False,):
                        source=fixture(kind,repeat,complex_args,trap_arg);bins=[]
                        for label,opts in [('ref',['--no-opt']),('old',[]),('new',['--ipa-v97','--ipa-v97-stats']),('noinline',['--ipa-v97','--ipa-v97-stats','--no-inline'])]:
                            ex,log=compile_one(source,label,opts);bins.append(ex);compiled+=1
                            if label in ('new','noinline'):
                                m=re.search(rb'V97_IPA proved=(\d+) rewritten=(\d+) removed_ir=(\d+) direct_calls=(\d+)',log)
                                assert m,log
                                pr,rw,rm,dc=map(int,m.groups());assert pr==expected_proved,(kind,log)
                                assert rw<=pr and (not rw or rm>0)
                                if label=='noinline':assert not dc
                                proved+=pr;rewritten+=rw;direct+=dc
                        inputs=[(a,b) for a in (0,1,9,10,MASK) for b in (0,1,7)]
                        inputs.extend((rng.getrandbits(64),rng.randrange(16) if kind=='loop' else rng.getrandbits(64)) for _ in range(16))
                        for a,b in inputs:
                            data=struct.pack('<2Q',a,b);expected=oracle(kind,a,b,repeat,complex_args,trap_arg)
                            for ex in bins:
                                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                                assert (q.returncode,q.stdout,q.stderr)==expected,(kind,repeat,complex_args,trap_arg,a,b,ex,q,expected)
                            checks+=1
                        for ex in bins:
                            q=subprocess.run([ex],input=b'x'*15,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                        checks+=1
        assert rewritten and direct
        print('V97_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'proved',proved,'rewritten',rewritten,'direct_calls',direct,flush=True)
if __name__=='__main__':main()
