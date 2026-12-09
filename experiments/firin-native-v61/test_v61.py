"""Independent dominance, phi completeness, local/effect SSA and native parity."""
import json,os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v59'))
import test_v59
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v61.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def validate(lines):
    graphs=[];g=None
    for line in lines.splitlines():
        x=json.loads(line);k=x['kind']
        if k=='body':
            assert g is None;g={'meta':x,'blocks':{},'edges':set(),'values':{},'incoming':[]}
        elif k=='block':assert x['id'] not in g['blocks'];g['blocks'][x['id']]=x
        elif k=='edge':g['edges'].add((x['from'],x['to']))
        elif k=='value':assert x['id'] not in g['values'];g['values'][x['id']]=x
        elif k=='incoming':g['incoming'].append(x)
        elif k=='end_body':
            assert len(g['blocks'])==x['blocks'] and len(g['values'])==x['values']
            graphs.append(g);g=None
        else:raise AssertionError(x)
    assert g is None and graphs
    for g in graphs:
        blocks=g['blocks'];values=g['values'];edges=g['edges'];root=0
        pred={b:{a for a,c in edges if c==b} for b in blocks}
        assert all(a in blocks and b in blocks for a,b in edges)
        assert not pred[0] and all(len(pred[b])==v['preds'] for b,v in blocks.items())
        dom={b:set(blocks) if b else {0} for b in blocks}
        while True:
            new={b:({b}|set.intersection(*(dom[a] for a in pred[b]))) if b else {0} for b in blocks}
            if new==dom:break
            dom=new
        for v in values.values():
            b=v['block'];assert b in blocks
            for i in v['inputs']:
                u=values[i];assert u['block'] in dom[b],(u,v,dom)
                if u['block']==b:assert i<v['id'],(u,v)
            if v['op']=='phi':
                incoming=[x for x in g['incoming'] if x['phi']==v['id']]
                assert {x['from'] for x in incoming}==pred[b] and len(incoming)==len(pred[b]) and len(incoming)>1
                for x in incoming:
                    u=values[x['value']]
                    assert u['type']==v['type'] and u['block'] in dom[x['from']],(x,u,v)
            if v['op']=='effect':
                assert v['type']==5 and len(v['inputs'])==2 and values[v['inputs'][0]]['type']==5
            if v['op'] in ('read','write','aload','astore','call','mod','exit','ret'):
                assert values[v['inputs'][-1]]['type']==5,v
        for b in blocks:
            phis=[v for v in values.values() if v['block']==b and v['op']=='phi']
            assert len(phis)==(g['meta']['locals']+1 if len(pred[b])>1 else 0)
        assert all(values[x['phi']]['op']=='phi' for x in g['incoming'])
    return graphs
def main():
    test_v59.main()
    rng=random.Random(61061)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=graphs=phis=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        fixtures=[
          ('exit 0\n',b'',b''),
          ('let a=input64\nlet t=1\nif a<7\nset t=8\nelse\nset t=9\nend\nwrite64 t\nexit 0\n',struct.pack('<Q',5),struct.pack('<Q',8)),
          ('fn f(a)\nlet t=0\nwhile t<a\nset t=t+1\nend\nreturn t\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n',struct.pack('<Q',17),struct.pack('<Q',17)),
          ('array a[8]\nlet k=input64\nlet v=input64\nset a[k]=v\nwrite64 a[k]%7\nexit 0\n',struct.pack('<QQ',3,17),struct.pack('<Q',3)),
          ('fn f(a)\nwhile a<9\nreturn a\nend\nreturn a+1\nend\nlet a=input64\nwrite64 f(a)\nexit 0\n',struct.pack('<Q',3),struct.pack('<Q',3)),
        ]
        for j in range(128):
            n=rng.randrange(0,35);a=rng.getrandbits(64);k=rng.randrange(1,12);t=0
            for i in range(1,n+1):
                if i==k:continue
                if i==k+3:break
                t=((t+a)^i)&MASK
            source='let n=input64\nlet a=input64\nlet k=input64\nlet i=0\nlet t=0\nwhile i<n\nset i=i+1\nif i==k\ncontinue\nend\nif i==k+3\nbreak\nend\nset t=(t+a)^i\nend\nwrite64 t\nexit 0\n'
            fixtures.append((source,struct.pack('<3Q',n,a,k),struct.pack('<Q',t)))
        for source,data,wanted in fixtures:
            src.write_text(source);a=p/'plain';b=p/'dump';a.unlink(missing_ok=True);b.unlink(missing_ok=True)
            subprocess.run([c,src,'-o',a,*mode],check=True)
            q=subprocess.run([c,src,'-o',b,*mode,'--dump-ssa'],capture_output=True,check=True)
            gs=validate(q.stderr);graphs+=len(gs);phis+=sum(v['op']=='phi' for g in gs for v in g['values'].values())
            assert a.read_bytes()==b.read_bytes(),'SSA changed native code'
            q=subprocess.run([b],input=data,capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(0,wanted,b'')
            checks+=1
        # Bounded many-block stress (no repeated timing; inspect graph only).
        source='let a=input64\nlet t=0\n'+('if a<5\nset t=t+1\nelse\nset t=t+2\nend\n'*200)+'write64 t\nexit 0\n'
        src.write_text(source);b.unlink(missing_ok=True)
        q=subprocess.run([c,src,'-o',b,*mode,'--dump-ssa'],capture_output=True,check=True)
        gs=validate(q.stderr);graphs+=len(gs);phis+=sum(v['op']=='phi' for g in gs for v in g['values'].values())
        q=subprocess.run([b],input=struct.pack('<Q',1),capture_output=True,timeout=5)
        assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<Q',200),b'')
    print('V61_SSA_REPORT',checks,'byte-identical native cases,',graphs,'graphs,',phis,'phi nodes, dominance and effect guards PASS')
if __name__=='__main__':main()
