"""Independent capacity and round-order regression for the S171 launcher."""
from collections import Counter
from pathlib import Path
import os, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
MASK=(1<<64)-1

def expected_order(count):
    rng=107107
    for k in range(106):
        order=list(range(count))
        for i in range(count,1,-1):
            rng^=(rng<<13)&MASK; rng^=rng>>7; rng^=(rng<<17)&MASK
            j=rng%i; order[i-1],order[j]=order[j],order[i-1]
        if k>=5: yield from order

def main():
    cc=os.environ.get('CC','gcc'); assert cc in ('gcc','clang')
    with tempfile.TemporaryDirectory() as d:
        t=Path(d); exe=t/'launcher'; inp=t/'input'; inp.write_bytes(b'')
        subprocess.run([cc,'-std=c17','-Wall','-Wextra','-Werror','-O2',ROOT/'launch_s171.c','-o',exe],check=True)
        checked=0
        for count in (2,10,11,16):
            p=subprocess.run([exe,inp,*['/bin/true']*count],capture_output=True,text=True,timeout=30,check=True)
            rows=[tuple(map(int,line.split())) for line in p.stdout.splitlines()]
            assert len(rows)==101*count and all(ns>0 for _,ns in rows)
            assert [i for i,_ in rows]==list(expected_order(count))
            assert Counter(i for i,_ in rows)==dict.fromkeys(range(count),101)
            checked+=len(rows)
        for count in (0,1,17):
            p=subprocess.run([exe,inp,*['/bin/true']*count],capture_output=True,text=True,timeout=10)
            assert p.returncode==2 and not p.stdout and 'expected 2..16' in p.stderr
        for prog,rc in (('/nonexistent-s171-program',3),('/bin/false',4)):
            p=subprocess.run([exe,inp,prog,prog],capture_output=True,text=True,timeout=10)
            assert p.returncode==rc and not p.stdout
        print(f'S171_LAUNCHER_CAPACITY rows={checked} valid=4 invalid=3 child_failures=2 PASS',flush=True)
if __name__=='__main__':main()
