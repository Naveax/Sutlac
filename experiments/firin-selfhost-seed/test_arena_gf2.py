"""Independent bounded-arena state model and polynomial product oracle."""
import pathlib
import random
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
CAP=64
def model(commands):
    cells=[None]*CAP
    generations=[0]*CAP
    output=[]
    for op,h,v in commands:
        if op==1:
            assert h==0 and v==0
            i=next((i for i,x in enumerate(cells) if x is None),None)
            if i is None:
                output.extend((2,0));continue
            generations[i]+=1
            cells[i]=0
            output.extend((0,generations[i]*CAP+i))
            continue
        i=h%CAP
        if cells[i] is None or h!=generations[i]*CAP+i:
            output.extend((1,0));continue
        if op==2:
            cells[i]=None;output.extend((0,0))
        elif op==3:output.extend((0,cells[i]))
        elif op==4:cells[i]=v;output.extend((0,0))
        else:raise AssertionError(op)
    return pack(*output)
def commands_payload(commands):
    return pack(len(commands),*(v for row in commands for v in row))
def polynomial(a,b):
    # Coefficient convolution over GF(2), independently of shift recurrence.
    bits_a=[i for i in range(64) if a&(1<<i)]
    bits_b=[i for i in range(64) if b&(1<<i)]
    c=[0]*128
    for i in bits_a:
        for j in bits_b:c[i+j]^=1
    z=sum(bit<<i for i,bit in enumerate(c))
    return pack(z&MAX,z>>64)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xA2B12)
    commands=[(1,0,0)]*65
    commands += [(4,64,MAX),(3,64,0),(2,64,0),(2,64,0),(3,64,0),
                 (1,0,0),(3,64,0),(4,64,123),(3,128,0),(4,128,42),(3,128,0)]
    commands += [(2,MAX,0),(3,0,0),(4,63,99)]
    streams=[[],commands,[(1,0,0)]*4096]
    for _ in range(32):
        stream=[]
        for _ in range(128):
            op=rng.randrange(1,5)
            h=rng.choice([rng.randrange(64,320),rng.getrandbits(64)])
            v=rng.getrandbits(64)
            stream.append((op,0,0) if op==1 else (op,h,v if op==4 else 0))
        streams.append(stream)
    invalid=[(pack(4097),65),(pack(1,0,0,0),65),(pack(1,5,0,0),65),
             (pack(1,1,1,0),65),(pack(1,1,0,1),65),(pack(1,2,64,1),65),
             (pack(1,3,64,1),65),(b"",74),(pack(1,1,0),74)]
    products=[(0,0),(0,MAX),(1,MAX),(MAX,MAX),(1<<63,1<<63),(1<<63,2)]
    products += [(1<<i,1<<j) for i in (0,1,7,31,32,63) for j in (0,1,7,31,32,63)]
    products += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(256)]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for mode,flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            arena,gf2=t/(mode+"_arena"),t/(mode+"_gf2")
            for name,out in [("arena_handles",arena),("gf2_carryless128",gf2)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,*flags],check=True,timeout=120)
            operations=0
            for stream in streams:
                assert run(arena,commands_payload(stream))==(0,model(stream)),mode
                operations+=len(stream)
            for data,status in invalid:
                assert run(arena,data)==(status,b""),(mode,data)
            for a,b in products:
                assert run(gf2,pack(a,b))==(0,polynomial(a,b)),(mode,a,b)
            assert run(gf2,b"")==run(gf2,pack(1))==(74,b"")
            print("ARENA_GF2",mode,"arena_streams",len(streams),"operations",operations,
                  "arena_rejects",len(invalid),"gf2",len(products)+2,"PASS",flush=True)
    print("GENERAL_HEAP NOT_RUN; FULL_GF2_OPTIMIZER_PORT NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()
