"""Fail fast before expensive benchmarking: fixture/reference table alignment."""
import pathlib,re,random
from fixtures import NAMES,fixture,argc,words_for,sizes
from support import pack
from goal import compare
R=pathlib.Path(__file__).resolve().parent
def main():
    c=(R/'reference.c').read_text();rs=(R/'reference.rs').read_text()
    ca=list(map(int,re.search(r'static const unsigned args\[\]=\{([^}]+)\}',c)[1].split(',')))
    ra=re.search(r'const ARGS:\[usize;(\d+)\]=\[([^\]]+)\]',rs)
    assert len(NAMES)==len(set(NAMES))==len(ca)==int(ra[1])
    assert ca==list(map(int,ra[2].split(',')))==[argc(n) for n in NAMES]
    for i,n in enumerate(NAMES):
        rng=random.Random(35035+i);tr,ho,fin=sizes(n)
        data=[pack(words_for(n,k,rng)) for k in (*tr,*ho,*fin)]
        assert len(set(data))==12 and all(len(x)==8*(1+argc(n)) for x in data),n
        assert fixture(n).endswith('\n') and 'write64' in fixture(n),n
    results={k:{m:{'median':100} for m in ('body_ns','process_ns','compile_ns')} for k in ('gcc','clang','g++','clang++','rustc')}
    results['Firin auto']={m:{'median':20} for m in ('body_ns','process_ns','compile_ns')}
    assert all(x['pass'] for x in compare(results,True).values())
    results['Firin auto']['body_ns']['median']=21
    assert not compare(results,True)['body_ns']['pass']
    print('V80_MANIFEST',len(NAMES),'cases and strict boundary PASS')
if __name__=='__main__':main()
