import pathlib
R=pathlib.Path(__file__).resolve().parent
NAMES=('array','array_state','register','constant_call','constant','empty','invariant','repeated','scheduled','super45','super81','dep0','dep1','dep2','dep4','dep8','scheduled_zero','scheduled_one','scheduled_negative','scheduled_pow2','scheduled_negpow2','lea7','lea11','lea13','lea17','lea19','lea21','lea37','lea41','lea73','chain3','chain6','chain12','reuse2','reuse4','reuse8')
def fixture(case):
    if case=='empty':return ('let n=input64\nwrite64 n\nexit 0\n')
    elif case=='register':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case in ('super45','super81'):return ('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[5:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case.startswith('dep') or case.startswith('lea'):
        return 'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[3:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('chain'):
        expr='t';terms=[('+','a'),('^','b'),('*','c'),('-','d'),('+','e'),('^','f')]
        for j in range(int(case[5:])):
            op,rhs=terms[j%6];expr=f'({expr}{op}{rhs})'
        return 'let n=input64\nlet i=0\nlet t=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdef')+'while i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('reuse'):
        expr='t'
        for j in range(int(case[5:])):expr=f'({expr}{"+^*-"[j%4]}a[k])'
        return 'array a[4096]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('scheduled'):return ('let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n')
    elif case=='repeated':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(a*b)+((a*b)^t)\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='invariant':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^(a*b))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant':return ('let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant_call':return ('fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    else:return ((R.parent/'firin-native-v16'/(case+'.stc')).read_text())

def argc(case):
    return 7 if case.startswith('chain') else 4 if case.startswith('scheduled') else 2 if case in ('register','invariant','repeated') or case.startswith('reuse') else 1 if case in ('super45','super81') or case.startswith(('dep','lea')) else 0
STRIDES={"scheduled_zero":0,"scheduled_one":1,"scheduled_negative":-1,"scheduled_pow2":256,"scheduled_negpow2":-256}
def words_for(case,n,rng):
    v=[n]+[rng.getrandbits(64) for _ in range(argc(case))]
    if case in STRIDES:v[4]=(STRIDES[case]-v[2])%2**64
    if case.startswith('reuse'):v[1]%=4096
    return v
