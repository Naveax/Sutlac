"""V62 independent backwards fixed-point liveness oracle, phi edge uses."""
import json,os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v61'))
import test_v61
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v62.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def verify_liveness(data):
    records=[json.loads(x) for x in data.splitlines()]
    graphs=test_v61.validate(b'\n'.join(json.dumps(x).encode() for x in records if x['kind'] not in ('live','pressure')))
    reports=[];g=None
    for x in records:
        if x['kind']=='body':g={'in':{},'out':{},'pressure':{}}
        elif x['kind']=='live':
            dest=g[x['side']].setdefault(x['block'],set())
            assert x['value'] not in dest
            dest.add(x['value'])
        elif x['kind']=='pressure':
            assert x['block'] not in g['pressure'];g['pressure'][x['block']]=x
        elif x['kind']=='end_body':reports.append(g)
    assert len(graphs)==len(reports)
    total=0
    for graph,report in zip(graphs,reports):
        blocks=graph['blocks'];vals=graph['values'];edges=graph['edges']
        real={k for k,v in vals.items() if v['type']<5}
        defs={b:{i for i in real if vals[i]['block']==b} for b in blocks}
        uses={b:set() for b in blocks}
        phi_uses={e:set() for e in edges}
        for v in vals.values():
            b=v['block'];uses[b].update(i for i in v['inputs'] if i in real and i not in defs[b])
        for x in graph['incoming']:
            if x['value'] in real:phi_uses[x['from'],vals[x['phi']]['block']].add(x['value'])
        succ={b:[v for u,v in edges if u==b] for b in blocks}
        ins={b:set() for b in blocks};outs={b:set() for b in blocks}
        rounds=0
        while True:
            rounds+=1;assert rounds<=len(blocks)+2
            newout={b:set().union(*(ins[v]|phi_uses[b,v] for v in succ[b])) for b in blocks}
            newin={b:uses[b]|(newout[b]-defs[b]) for b in blocks}
            if newin==ins and newout==outs:break
            ins,outs=newin,newout
        assert set(report['pressure'])==set(blocks)
        assert set(report['in'])<=set(blocks) and set(report['out'])<=set(blocks)
        for b in blocks:
            assert report['in'].get(b,set())==ins[b],(b,ins[b],report['in'])
            assert report['out'].get(b,set())==outs[b],(b,outs[b],report['out'])
            assert report['pressure'][b]['live_in']==len(ins[b])
            assert report['pressure'][b]['live_out']==len(outs[b])
            total+=len(ins[b])+len(outs[b])
    return len(graphs),total
def main():
    test_v61.main()
    rng=random.Random(62062)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=graphs=pairs=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        cases=[
            ('exit 0\n',b'',b''),
            ('fn f(a)\nwhile a<9\nreturn a\nend\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n',struct.pack('<Q',3),struct.pack('<Q',3)),
            ('array a[8]\nlet k=input64\nlet v=input64\nset a[k]=v\nwrite64 a[k]%7\nexit 0\n',struct.pack('<QQ',3,17),struct.pack('<Q',3))]
        for j in range(128):
            n=rng.randrange(0,24);a=rng.getrandbits(64);k=rng.randrange(1,9);v=0
            for i in range(1,n+1):
                if i==k:continue
                if i==k+3:break
                v=((v+a)^i)&MASK
            source='let n=input64\nlet a=input64\nlet k=input64\nlet i=0\nlet t=0\nwhile i<n\nset i=i+1\nif i==k\ncontinue\nend\nif i==k+3\nbreak\nend\nset t=(t+a)^i\nend\nwrite64 t\nexit 0\n'
            cases.append((source,struct.pack('<3Q',n,a,k),struct.pack('<Q',v)))
        cases.append(('let a=input64\nlet t=0\n'+('if a<5\nset t=t+1\nelse\nset t=t+2\nend\n'*200)+'write64 t\nexit 0\n',struct.pack('<Q',1),struct.pack('<Q',200)))
        for source,data,expected in cases:
            src.write_text(source);plain=p/'plain';dump=p/'dump';plain.unlink(missing_ok=True);dump.unlink(missing_ok=True)
            subprocess.run([compiler,src,'-o',plain,*mode],check=True)
            q=subprocess.run([compiler,src,'-o',dump,*mode,'--dump-liveness'],capture_output=True,check=True)
            ng,np=verify_liveness(q.stderr);graphs+=ng;pairs+=np
            assert plain.read_bytes()==dump.read_bytes()
            q=subprocess.run([dump],input=data,capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
            checks+=1
    print('V62_LIVE_REPORT',checks,'byte-identical native cases,',graphs,'graphs,',pairs,'live boundary pairs PASS')
if __name__=='__main__':main()
