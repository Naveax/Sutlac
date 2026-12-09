"""Independent V129 process-floor evidence audit; never a scored result."""
import copy,hashlib,json,math,os,pathlib,re,statistics,sys
R=pathlib.Path(__file__).resolve().parent
KEYS={'exit','push','entry','aa'}
DOMAINS={'native_ns':101,'python_ns':31}
PIN='ea03c7090c1b1de26d3cb4088c81c69f3e7df41d'
def require(ok):
    if not ok:raise ValueError('invalid process-floor evidence')
def load(path):
    def pairs(items):
        out={}
        for k,v in items:
            require(k not in out);out[k]=v
        return out
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,
                      parse_constant=lambda _:require(False))
def stats(raw):
    require(all(type(v) is int and v>0 for v in raw) and len(raw)>0)
    s=sorted(raw);n=len(s);m=statistics.median(s)
    return {'median':m,'p95':s[math.ceil(.95*n)-1],
            'p99':s[math.ceil(.99*n)-1],
            'mad':statistics.median(abs(x-m) for x in s)}
def order(o):
    require(type(o) is list and len(o)==4 and set(o)==KEYS)
def verify(r,head,cc):
    require(r['head']==head and r['bootstrap']==cc and r['diagnostic_only'] is True)
    p=r['provenance'];a=p['affinity']
    require(type(a) is list and len(a)==1 and type(a[0]) is int and a[0]>=0)
    require(p['launcher_source_sha1']==PIN)
    h=p['binary_sha256'];require(set(h)==KEYS and h['entry']==h['aa'])
    require(all(isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x)
                for x in [p['launcher_sha256'],*h.values()]))
    require(len(r['blocks'])==3 and set(r['median'])==set(DOMAINS))
    result={}
    for domain,n in DOMAINS.items():
        merged={k:[] for k in KEYS};ratios=[]
        for b in r['blocks']:
            order(b['native_order'])
            require(len(b['python_orders'])==31)
            for o in b['python_orders']:order(o)
            raw=b[domain];require(set(raw)==KEYS)
            for k in KEYS:
                require(type(raw[k]) is list and len(raw[k])==n)
                stats(raw[k]);merged[k].extend(raw[k])
            ratios.append(statistics.median(raw['aa'])/statistics.median(raw['entry']))
        summary={k:stats(v) for k,v in merged.items()}
        require(r['median'][domain]=={k:v['median'] for k,v in summary.items()})
        result[domain]={'samples_per_binary':3*n,'statistics':summary,
                        'aa_block_ratios':ratios,
                        'aa_envelope':max(1.0,*ratios,*(1/x for x in ratios))}
    return result
def selftest():
    h='a'*64;o=sorted(KEYS)
    b={'native_order':o,'python_orders':[o]*31}
    for d,n in DOMAINS.items():b[d]={k:[100]*n for k in KEYS}
    r={'head':'test','bootstrap':'gcc','diagnostic_only':True,
       'provenance':{'affinity':[0],'launcher_source_sha1':PIN,'launcher_sha256':h,
                     'binary_sha256':{k:h for k in KEYS}},
       'blocks':[copy.deepcopy(b) for _ in range(3)],
       'median':{d:{k:100 for k in KEYS} for d in DOMAINS}}
    require(verify(r,'test','gcc')['native_ns']['samples_per_binary']==303)
    mutations=[
        lambda x:x.update(head='wrong'),
        lambda x:x.update(diagnostic_only=False),
        lambda x:x['provenance'].update(affinity=[0,1]),
        lambda x:x['provenance']['binary_sha256'].update(aa='b'*64),
        lambda x:x['blocks'][0]['native_ns']['entry'].pop(),
        lambda x:x['blocks'][0]['python_ns']['push'].__setitem__(0,True),
        lambda x:x['blocks'][0]['native_ns']['exit'].__setitem__(0,0),
        lambda x:x['blocks'][0].update(native_order=['exit']*4),
        lambda x:x['blocks'][0]['python_orders'].pop(),
        lambda x:x['median']['native_ns'].update(entry=101),
    ]
    for mutate in mutations:
        x=copy.deepcopy(r);mutate(x)
        try:verify(x,'test','gcc')
        except ValueError:continue
        raise AssertionError('tampering accepted')
    print('V129_PROCESS_AUDIT_SELFTEST 11 PASS',flush=True)
def main():
    selftest()
    if sys.argv[1:]==['--selftest']:return
    p=R/'v129_process_floor.json'
    report={'head':os.environ['EXPECTED'],'bootstrap':os.environ['CC'],
            'diagnostic_only':True,'raw_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
            'domains':verify(load(p),os.environ['EXPECTED'],os.environ['CC'])}
    (R/'v129_process_floor_audit.json').write_text(json.dumps(report,indent=2))
    print('V129_PROCESS_AUDIT',json.dumps(report),flush=True)
if __name__=='__main__':main()
