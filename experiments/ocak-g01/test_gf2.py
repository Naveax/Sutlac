"""OCAK G01 exact GF(2) low-word contract; optional native FIRIN execution."""
import argparse
import pathlib
import random
import struct
import subprocess
import tempfile

MASK=(1<<64)-1

def oracle(a,b):
    value=0
    for i in range(64):
        if b & (1<<i):
            value ^= a<<i
    return value&MASK

def recurrence(a,b):
    value=0
    for _ in range(64):
        if b%2==1:
            value ^= a
        a=(a<<1)&MASK
        b>>=1
    return value

def vectors():
    edges=[0,1,2,3,1<<63,(1<<63)-1,MASK-1,MASK,0xaaaaaaaaaaaaaaaa,0x5555555555555555]
    yield from ((a,b) for a in edges for b in edges)
    rng=random.Random(0x0CA60001)
    for _ in range(512):
        yield rng.getrandbits(64),rng.getrandbits(64)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--firin',type=pathlib.Path)
    args=parser.parse_args()
    cases=list(vectors())
    for a,b in cases:
        assert recurrence(a,b)==oracle(a,b)==oracle(b,a)
    print('OCAK_GF2_ORACLE',len(cases),'PASS',flush=True)
    if args.firin is None:
        print('FIRIN_NATIVE UNVERIFIED; GPU UNVERIFIED')
        return
    src=pathlib.Path(__file__).with_name('gf2_clmul_lo.stc')
    with tempfile.TemporaryDirectory() as tmp:
        for mode,flags in enumerate((['--no-opt'],['--auto-v109'])):
            out=pathlib.Path(tmp)/str(mode)
            subprocess.run([str(args.firin.resolve()),str(src),'-o',str(out),*flags],check=True,timeout=120)
            for a,b in cases:
                p=subprocess.run([str(out)],input=struct.pack('<QQ',a,b),capture_output=True,timeout=5)
                assert (p.returncode,p.stdout,p.stderr)==(0,struct.pack('<Q',oracle(a,b)),b'')
    print('OCAK_GF2_NATIVE',len(cases)*2,'PASS; GPU UNVERIFIED')

if __name__=='__main__':
    main()
