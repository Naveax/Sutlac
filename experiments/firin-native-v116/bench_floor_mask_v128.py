"""Same-host targeted V110 regression reproducer; fixed source, no training."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,sys,tempfile,time
from test_v116 import build,pack,fixture,words_for,expected,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from final_bench import stats,compile_one
from support import run,host,digest
def div_model(v):
    """Algorithmic division counts, NOT hardware counters or timings."""
    count,a,b,c,d=v
    stride=(b+d)&MASK;first=(a*b+c*d)&MASK
    power=lambda x:x!=0 and (x&(x-1))==0
    if count<1048576 or stride==0 or power(stride) or power((-stride)&MASK):
        return {'floor_path':False,'legacy':0,'q1_a':0,'q1_ab':0}
    total=qa=qb=skipped=0
    skip=min(64,((count&-count)*(stride&-stride)).bit_length()-1) if count%2==0 else 0
    for j in range(64):
        n,m,x,y=count,1<<j,stride,first
        before=total
        while True:
            if x>=m:
                q,x=divmod(x,m);total+=1;qa+=q==1
            if y>=m:
                q,y=divmod(y,m);total+=1;qb+=q==1
            z=x*n+y
            if z<m:break
            n,y=divmod(z,m);total+=1;m,x=x,m
        if j<skip:skipped+=total-before
    adjusted=count
    if count&1:adjusted=count+(1 if count&2 else -1)
    odd_skip=min(64,((adjusted&-adjusted)*(stride&-stride)).bit_length()-1)
    odd_total=0
    for j in range(odd_skip,64):
        n,m,x,y=adjusted,1<<j,stride,first
        while True:
            if x>=m:x%=m;odd_total+=1
            if y>=m:y%=m;odd_total+=1
            z=x*n+y
            if z<m:break
            n,y=divmod(z,m);odd_total+=1;m,x=x,m
    rounded={}
    for block in (8,16,32):
        r=count&(block-1)
        adj=count-r if r<=block//2 else count+block-r
        bits=min(64,((adj&-adj)*(stride&-stride)).bit_length()-1)
        divisions=0
        for j in range(bits,64):
            n,m,x,y=adj,1<<j,stride,first
            while True:
                if x>=m:x%=m;divisions+=1
                if y>=m:y%=m;divisions+=1
                z=x*n+y
                if z<m:break
                n,y=divmod(z,m);divisions+=1;m,x=x,m
        rounded[str(block)]={'skipped_bits':bits,'divisions':divisions,'endpoint_terms':abs(adj-count)}
    adaptive={str(k): (rounded['32'] if adj%(1<<k)==0 else {'skipped_bits':0,'divisions':total,'endpoint_terms':0}) for k in (8,12)}
    signed_stride=min(stride,(-stride)&MASK)
    cost12=adaptive['12'] if signed_stride<=65535 or rounded['32']['skipped_bits']==64 else {'skipped_bits':0,'divisions':total,'endpoint_terms':0}
    return {'floor_path':True,'cost12':cost12,'adaptive':adaptive,'rounded':rounded,'period_odd_skipped_bits':odd_skip,'period_odd_divisions':odd_total,'legacy':total,'q1_a':total-qa,'q1_ab':total-qa-qb,
            'removed_a':qa,'removed_b':qb,'period_skipped_bits':skip,'period_divisions':total-skipped}
def entry_offset(binary):
    data=binary.read_bytes()
    assert data[:6]==b'\x7fELF\x02\x01'
    entry,phoff=struct.unpack_from('<QQ',data,24)
    entsize,count=struct.unpack_from('<HH',data,54)
    for i in range(count):
        typ,flags,offset,addr,_,filesz,_,_=struct.unpack_from('<II6Q',data,phoff+i*entsize)
        if typ==1 and flags&1 and addr<=entry<addr+filesz:
            return offset+entry-addr,offset+filesz
    raise ValueError('entry is not in executable file-backed PT_LOAD')
def main():
    pins={'frozen_floor_inputs.json':'acd1b824d4a1f33d22a2c3149572b50e98ff930f','frozen_odd_floor_inputs.json':'76bb40b5441339de0e90864f7fb5cca3c8d848eb','frozen_rounded_floor_inputs.json':'5d5a7db6433e2ef84acc2735aad03bb0057b7240'}
    for name,sha in pins.items():
        data=(R/name).read_bytes();assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha,name
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(116117);rows=[]
    frozen=json.loads((R/'frozen_floor_inputs.json').read_text())
    assert set(frozen)=={'v116','v116.1'} and all(len(v)==63 for v in frozen.values())
    odd=json.loads((R/'frozen_odd_floor_inputs.json').read_text())
    assert len(odd)==54 and all(int(row['n'])&1 for row in odd)
    frozen['v116.4-odd']=odd
    rounded=json.loads((R/'frozen_rounded_floor_inputs.json').read_text())
    assert len(rounded)==72
    frozen['v116.5-rounded']=rounded
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);binscc={v:p/f'cc{v}' for v in (80,89,99,109,116)}
        for v,cc in binscc.items():build(cc,v)
        src=p/'case.stc';env=dict(os.environ)
        for name in ('largegold','large22','largeneg','scheduled','scheduled_zero','scheduled_one','scheduled_negative','scheduled_pow2','scheduled_negpow2'):
            src.write_text(fixture(name));bins={};commands={};meta={}
            modes=[('v80',80,['--auto-math']),('v89',89,['--auto-v89']),('v99',99,['--auto-v99']),('v109',109,['--auto-v109']),('v116',116,['--auto-v109','--floor-v116','--floor-v116-stats'])]
            for suffix in ('reduce','shrd','branchless','branchless-reduce','q1-a','q1-ab','period','period-odd','period8','period16','period-adapt8','period-adapt12','period-cost12'):
                modes.append((suffix,116,['--auto-v109','--floor-v116-'+suffix,'--floor-v116-stats']))
            for suffix in ('reverse','reverse-exact12','exact12'):
                modes.append((suffix,116,['--auto-v109','--floor-v117-'+suffix,'--floor-v116-stats']))
            modes.append(('legacy',116,['--auto-v109']))
            modes.append(('mask128',116,['--auto-v109','--floor-v116-period-adapt12-mask128','--floor-v116-stats']))
            for label,v,flags in modes:
                ex=p/label;bins[label]=ex;commands[label]=[binscc[v],src,'-o',ex,*flags,'--bench-kernel']
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:ct[k].append(compile_one(commands[k],bins[k],env))
            for k in bins:meta[k]={'bytes':bins[k].stat().st_size,'sha256':digest(bins[k]),'compile_ns':stats(ct[k])}
            assert bins['legacy'].read_bytes()==bins['v109'].read_bytes(), name
            disassembly={}
            for k in bins:
                start,stop=entry_offset(bins[k])
                disassembly[k]=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',f'--start-address={start}',f'--stop-address={stop}',str(bins[k])],text=True)
            (R/('disasm_'+name+'.json')).write_text(json.dumps(disassembly))
            for dataset,records in frozen.items():
              cases=[row for row in records if row['case']==name]
              assert len(cases)=={'v116':7,'v116.1':7,'v116.4-odd':6,'v116.5-rounded':8}[dataset]
              for record in cases:
                data=bytes.fromhex(record['input']);v=struct.unpack('<5Q',data);n=v[0]
                assert str(n)==record['n']
                want=pack((expected(n,0,*v[1:],0,0)[-1],))
                vals={k:[] for k in bins}
                for j in range(106):
                    order=list(bins);rng.shuffle(order)
                    for k in order:
                        ns=run(bins[k],data,True,want)
                        if j>=5:vals[k].append(ns)
                row={'dataset':dataset,'case':name,'n':str(n),'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'division_model':div_model(v),'meta':meta,'raw':vals,'summary':{k:stats(v) for k,v in vals.items()}}
                rows.append(row);print('V128_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta','summary')}),flush=True)
    assert len(rows)==252 and len({(v['dataset'],v['case'],v['n'],v['input']) for v in rows})==252
    for row in rows:
        assert all(len(v)==101 for v in row['raw'].values())
        assert row['p50']=={k:statistics.median(v) for k,v in row['raw'].items()}
        assert row['summary']=={k:stats(v) for k,v in row['raw'].items()}
    print('V128_FLOOR_REPORT_VERIFIED',len(rows),'regressions_vs_adapt12',sum(row['p50']['mask128']>1.1*row['p50']['period-adapt12'] for row in rows),'regressions_vs_v109',sum(row['p50']['mask128']>1.1*row['p50']['v109'] for row in rows),flush=True)
    (R/'v128_bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','cc'),'host':host(),'rows':rows,'regressions':{k:[{'dataset':row['dataset'],'case':row['case'],'n':row['n'],'ratio':row['p50'][k]/row['p50']['v109']} for row in rows if row['p50'][k]>1.1*row['p50']['v109']] for k in rows[0]['p50']}},indent=2))
if __name__=='__main__':main()
