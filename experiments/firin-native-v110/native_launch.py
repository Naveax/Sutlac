"""Native launch boundary, separate from legacy Python pipe timing."""
import pathlib,subprocess
R=pathlib.Path(__file__).resolve().parent
def measure(launcher,ordinary,data,p):
    keys=['Firin auto',*(['Firin V99'] if 'Firin V99' in ordinary else ['Firin V108']),'gcc','clang','g++','clang++','rustc']
    inp=p/'native_input.bin';inp.write_bytes(data)
    q=subprocess.run([launcher,inp,*[ordinary[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
    vals={k:[] for k in keys}
    for line in q.stdout.splitlines():
        i,elapsed=map(int,line.split());assert 0<=i<len(keys) and elapsed>0
        vals[keys[i]].append(elapsed)
    assert all(len(x)==101 for x in vals.values())
    return vals
