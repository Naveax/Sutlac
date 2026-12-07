import pathlib
R=pathlib.Path(__file__).resolve().parent
NAMES=('array','array_state','register','constant_call','constant','empty','invariant','repeated','scheduled','super45','super81')
def fixture(case):
    if case=='empty':return ('let n=input64\nwrite64 n\nexit 0\n')
    elif case=='register':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case in ('super45','super81'):return ('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[5:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='scheduled':return ('let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n')
    elif case=='repeated':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(a*b)+((a*b)^t)\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='invariant':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^(a*b))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant':return ('let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant_call':return ('fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    else:return ((R.parent/'firin-native-v16'/(case+'.stc')).read_text())

def argc(case):
    return 4 if case=='scheduled' else 2 if case in ('register','invariant','repeated') else 1 if case in ('super45','super81') else 0
