"""Independent interval model for the bounded variable-size arena."""
import pathlib
import random
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
class Model:
    def __init__(self):
        self.blocks={}
        self.generation=[0]*64
    def step(self,cmd):
        op,h,off,v=cmd
        if op==1:
            slot=next((i for i in range(64) if i not in self.blocks),None)
            if slot is None:return (2,0)
            for pos in range(0,257-h,off):
                if all(pos+h<=start or start+len(data)<=pos for start,data in self.blocks.values()):
                    self.generation[slot]+=1
                    self.blocks[slot]=(pos,[0]*h)
                    return (0,64*self.generation[slot]+slot)
            return (2,0)
        slot=h%64
        if slot not in self.blocks or h!=64*self.generation[slot]+slot:return (1,0)
        start,data=self.blocks[slot]
        if op==2:
            del self.blocks[slot];return (0,0)
        if off>=len(data):return (1,0)
        if op==3:return (0,data[off])
        data[off]=v
        return (0,0)
def payload(commands):
    return pack(len(commands),*(v for row in commands for v in row))
def expected(commands):
    m=Model()
    return pack(*(v for row in commands for v in m.step(row)))
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xB02016)
    # Fragmentation, alignment gaps, exhaustion, stale handles, full block.
    streams=[[],[(1,256,1,0),(4,64,255,MAX),(3,64,255,0),
                  (3,64,256,0),(1,1,1,0),(2,64,0,0),(2,64,0,0),
                  (1,256,256,0),(3,128,255,0),(4,64,0,123),(3,128,0,0)],
             [(1,1,1,0)]*65,
             [(1,64,1,0)]*4+[(2,65,0,0),(2,67,0,0),(1,100,1,0),(1,64,128,0),(1,64,64,0)],
             [(1,1,1,0),(2,64,0,0)]*2048]
    for _ in range(48):
        m=Model();rows=[];history=[]
        for _ in range(160):
            op=rng.choices([1,2,3,4],[4,3,2,3])[0]
            live=[64*m.generation[s]+s for s in m.blocks]
            if op==1:row=(1,rng.randrange(1,257),rng.choice([1,2,3,4,8,16,31,64,128,256]),0)
            else:
                h=rng.choice(live+history+[0,MAX,rng.getrandbits(64)])
                off=0 if op==2 else rng.choice([0,1,255,256,MAX,rng.randrange(256)])
                row=(op,h,off,rng.getrandbits(64) if op==4 else 0)
            status,value=m.step(row)
            if op==1 and status==0:history.append(value)
            rows.append(row)
        streams.append(rows)
    invalid=[(pack(4097),65),(pack(1,1,0,1,0),65),(pack(1,1,257,1,0),65),
             (pack(1,1,1,0,0),65),(pack(1,1,1,257,0),65),
             (pack(1,1,1,1,1),65),(pack(1,0,0,0,0),65),
             (pack(1,5,0,0,0),65),(pack(1,2,64,1,0),65),
             (pack(1,3,64,0,1),65),(b"",74),(pack(1,1,4,1),74)]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            exe=t/flag[2:]
            subprocess.run([cc,ROOT/"arena_blocks.stc","-o",exe,flag],check=True,timeout=120)
            operations=0
            for rows in streams:
                assert run(exe,payload(rows))==(0,expected(rows)),(flag,rows[:10])
                operations+=len(rows)
            for raw,status in invalid:
                assert run(exe,raw)==(status,b""),(flag,raw)
            print("BLOCK_ARENA",flag,len(streams),"streams",operations,"operations",len(invalid),"rejects PASS",flush=True)
    print("GENERAL_HEAP NOT_RUN; STATIC_OWNERSHIP NOT_RUN")
if __name__=="__main__":main()
