"""Exhaustive 7-toggle interaction matrix on fixed semantic probes.
Independent no-opt output/exit reference; preserve original inputs and failures."""
import hashlib,itertools,json,os,pathlib,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
P=R.parent/'firin-native-v24'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
TOGGLES=['--no-reg-direct','--no-mem-opt','--no-const-call','--no-const-fold','--no-dce','--no-virtual-array','--no-inline']
def words(*x):return struct.pack('<'+'Q'*len(x),*x)
def main():
    cases={}
    for name in ('array','array_state','nested','early','predicate','width','sum'):
        cases[name]=((R.parent/'firin-native-v16'/(name+'.stc')).read_text(),[words(n) for n in (0,2,17)])
    cases['calls']=('fn f(a)\nreturn a%17\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+f(123)\nset i=i+1\nend\nwrite64 t\nexit 0\n',[words(n) for n in (0,2,17)])
    cases['register']=('let a=input64\nlet b=input64\nset a=b-a\nset b=a+b\nwrite64 a\nwrite64 b\nexit 0\n',[words(7,9),words(9,7),words(2**64-1,0)])
    cases['mod_trap']=('let n=input64\nlet t=0\nset t=7%n\nwrite64 9\nexit 0\n',[words(0),words(1)])
    cases['bounds_trap']=('array a[2]\nlet n=input64\nlet t=0\nset t=a[n]\nwrite64 9\nexit 0\n',[words(0),words(2)])
    cases['read_effect']=('let n=input64\nset n=input64\nwrite64 input64\nexit 0\n',[words(1,2,3),words(1,2)])
    modes=[tuple(flag for flag,bit in zip(TOGGLES,bits) if bit) for bits in itertools.product((0,1),repeat=len(TOGGLES))]
    extra=[('--no-compose',),('--no-init-fold',),('--no-reduce',),('--no-vector',),('--sse2',),('--avx2',),('--no-compose','--no-vector'),('--no-compose','--sse2'),('--no-compose','--avx2'),('--no-opt',)]
    rows=[];runs=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'src.stc';exe=p/'exe'
        subprocess.run([os.environ.get('CC','gcc'),*FLAGS,P/'firin_v24.c','-o',c],check=True)
        def build(flags):
            exe.unlink(missing_ok=True);subprocess.run([c,src,'-o',exe,*flags],check=True,capture_output=True,timeout=10)
        def execute(data):
            q=subprocess.run([exe],input=data,capture_output=True,timeout=10);return q.returncode,q.stdout,q.stderr
        for name,(source,inputs) in cases.items():
            src.write_text(source);build(('--no-opt',));expected=[execute(x) for x in inputs]
            for flags in modes+extra:
                build(flags);actual=[execute(x) for x in inputs]
                assert actual==expected,(name,flags,actual,expected)
                runs+=len(inputs);rows.append({'case':name,'flags':flags,'bytes':exe.stat().st_size,'executions':len(inputs)})
    report={'head':os.getenv('EXPECTED','local'),'compiler_sha256':hashlib.sha256((P/'firin_v24.c').read_bytes()).hexdigest(),'cases':len(cases),'factorial_modes':len(modes),'extra_modes':len(extra),'builds':len(rows),'executions':runs,'rows':rows}
    (R/'interaction_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('INTERACTION_REPORT '+json.dumps({k:v for k,v in report.items() if k!='rows'}))
if __name__=='__main__':main()
