"""Conservative lexical backedge admission: independent finite CFG model.
Abstract IR only; exact native emitter parity is tested separately in hosted CI.
"""
from itertools import product
import random
LIMIT=32

def policy(ops):
    last=0; count=0; selected=False
    for i,(op,v) in enumerate(ops):
        if op==50:
            count+=1;last=i+1
        if op in (15,16) and v<=i and v<last:
            selected=True
    return selected or count>=LIMIT

def required(ops):
    # Independent graph reachability: a cyclic reachable op50 may execute
    # arbitrarily often; otherwise fewer than 32 distinct sites cannot reach
    # 1,048,576 eligible elements (at most 32,768 per call).
    n=len(ops)
    graph=[[] for _ in ops]
    for i,(op,v) in enumerate(ops):
        if op in (15,16):graph[i].append(v)
        if op not in (10,16) and i+1<n:graph[i].append(i+1)
    def reach(starts):
        seen=set();todo=list(starts)
        while todo:
            v=todo.pop()
            if v in seen:continue
            seen.add(v);todo.extend(graph[v])
        return seen
    sites={i for i in reach([0]) if ops[i][0]==50}
    return len(sites)>=LIMIT or any(i in reach(graph[i]) for i in sites)

def main():
    rows=selected=needed=extra=0
    def check(ops):
        nonlocal rows,selected,needed,extra
        a=policy(ops);b=required(ops)
        assert a or not b,ops
        rows+=1;selected+=a;needed+=b;extra+=a and not b
    opts=[(1,0),(50,0)]+[(op,i) for op in (15,16) for i in range(4)]
    for ops in product(opts,repeat=4):check(ops+((10,0),))
    rng=random.Random(177)
    for _ in range(20000):
        n=rng.randrange(1,81);ops=[]
        for i in range(n):
            op=rng.choice((1,50,50,15,16));v=rng.randrange(n+1) if op in (15,16) else 0
            ops.append((op,v))
        check(ops+[(10,0)])
    for n in (0,1,30,31,32,33,64):
        ops=[(50,0)]*n+[(10,0)]
        assert policy(ops)==(n>=LIMIT);check(ops)
    for ops,expect in [([(50,0),(1,0),(15,1),(10,0)],False), ([(1,0),(50,0),(15,1),(10,0)],True), ([(1,0),(50,0),(16,0),(10,0)],True), ([(15,2),(50,0),(10,0)],False), ([(16,3),(50,0),(16,1),(10,0)],True)]:
        assert policy(ops)==expect;check(ops)
    print(f'S177_CFG_MODEL cases={rows} selected={selected} required={needed} conservative_extra={extra} false_negatives=0 PASS')
if __name__=='__main__':main()
