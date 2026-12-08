"""Measured, source-bound profile selection for Fırın's pure body benchmark ABI.
No compiler IR instrumentation. Train only on supplied training inputs; held-out
inputs are used only for a release guard. No timing overhead subtraction."""
import argparse,hashlib,itertools,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile
# Exhaustive seven-pass core; other three toggles tested singly and
# paired with each core toggle or each other. No claim of global optimum.
CORE=('super','schedule','cse','licm','strength','reg-direct','mem-opt')
EXTRA=('const-call','init-fold','virtual-array')
NEW=('stream-live','pair-loop','rotate-loop','repeated-loop')
def make_modes():
    groups=[()] + [(x,) for x in CORE+EXTRA]
    for n in range(2,len(CORE)+1):
        groups.extend(itertools.combinations(CORE,n))
    groups.extend((x,y) for x in CORE for y in EXTRA)
    groups.extend(itertools.combinations(EXTRA,2))
    # All subsets of four new passes, and cross pairs with old single passes.
    for n in range(1,len(NEW)+1):groups.extend(itertools.combinations(NEW,n))
    groups.extend((x,y) for x in CORE+EXTRA for y in NEW)
    groups.append(('pair-simd',))
    groups.extend((x,'pair-simd') for x in CORE+EXTRA+NEW)
    latest=('pair-avx2','pair-avx512','dependency-loop','pair-closed','super-lea','register-chain','array-reuse')
    groups.extend((x,) for x in latest)
    groups.extend((x,y) for x in CORE+EXTRA+NEW+('pair-simd',) for y in latest)
    groups.extend(itertools.combinations(latest,2))
    modes={'+'.join(g) if g else 'default':tuple('--no-'+x for x in g) for g in groups}
    for a,b,c in itertools.product((1,8,16,32,64),(8,16,32,64,128,256,512),(16,32,64,128,256,512,1024)):
        if a<=b<=c and (a,b,c)!=(1,32,64):modes[f't{a}-{b}-{c}']=(f'--pair-sse2-min={a}',f'--pair-avx2-min={b}',f'--pair-avx512-min={c}')
    recent=('recurrence-window','recurrence-even','odd-affine','pair-floor','hash-loop','io-fast')
    for n in (1,2):
        for g in itertools.combinations(recent,n):modes['+'.join(g)]=tuple('--no-'+x for x in g)
    modes['no-regression-fix']=('--no-regression-fix',)
    modes['mul-shift']=('--mul-policy=shift',)
    modes['mul-imul']=('--mul-policy=imul',)
    modes.update({'no-cell':('--no-invariant-cell',),'no-dynamic-simd':('--no-dynamic-reduce-simd',),
        'sse2':('--sse2',),'avx2':('--avx2',),'scalar':('--no-vector',),
        'parallel-lea':('--super-parallel',),'ssa-native':('--ssa-native',),
        'ssa-schedule':('--ssa-schedule',),'ssa-memory':('--ssa-memory',),
        'ssa-memory-no-forward':('--ssa-memory','--no-ssa-forward'),
        'ssa-memory-schedule':('--ssa-memory','--ssa-schedule')})
    return modes
MODES=make_modes()
assert len(MODES)==521 and len(set(MODES.values()))==521
def digest(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def host():
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    return {'machine':platform.machine(),'kernel':platform.release(),
            'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),
            'vendor':next(x.split(':',1)[1].strip() for x in info if x.startswith('vendor_id')),
            'flags':next(x.split(':',1)[1].split() for x in info if x.startswith('flags')),
            'boot':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'affinity':sorted(os.sched_getaffinity(0))}
def pack(words):
    if not isinstance(words,list) or len(words)>64 or any(type(x)!=int or not 0<=x<2**64 for x in words):raise ValueError('invalid input words')
    return struct.pack('<'+'Q'*len(words),*words)
def corpus(path):
    o=json.loads(pathlib.Path(path).read_text())
    if set(o)!= {'train','holdout'}:raise ValueError('corpus must contain train and holdout only')
    a,b=([pack(x) for x in o[k]] for k in ('train','holdout'))
    if not 2<=len(a)<=16 or not 2<=len(b)<=16 or len(set(a+b))!=len(a+b):
        raise ValueError('need 2–16 unique inputs in each disjoint split')
    return a,b
def run(exe,data,timed,expected=None):
    q=subprocess.run([str(exe)],input=data,capture_output=True,timeout=15)
    if q.returncode or q.stderr or len(q.stdout)!=(16 if timed else 8):
        raise RuntimeError(f'invalid execution {exe}: {q.returncode}, {q.stderr!r}, {q.stdout!r}')
    if expected is not None and q.stdout[:8]!=expected:raise RuntimeError(f'checksum mismatch {exe}')
    return struct.unpack_from('<Q',q.stdout,8)[0] if timed else q.stdout
def build(compiler,source,out,flags):
    subprocess.run([str(compiler),str(source),'-o',str(out),*flags],check=True,capture_output=True,timeout=30)
def measure(bins,inputs,expected,reps,seed):
    rng=random.Random(seed);rows=[]
    for data,answer in zip(inputs,expected):
        samples={k:[] for k in bins}
        for i in range(reps+3):
            order=list(bins);rng.shuffle(order)
            for k in order:
                v=run(bins[k],data,True,answer)
                if i>=3:samples[k].append(v)
        med={k:statistics.median(v) for k,v in samples.items()}
        rows.append({'input_hex':data.hex(),'checksum':answer.hex(),'median_ns':med,'raw_ns':samples})
    return rows
def score(rows,k):
    return statistics.median(r['median_ns'][k]/max(1,r['median_ns']['default']) for r in rows)
def select_training(rows,modes,scores):
    eligible=[k for k in modes if k!='default' and scores[k]<=0.95
              and statistics.median(r['median_ns']['default']-r['median_ns'][k] for r in rows)>=50
              and all(r['median_ns'][k]<=r['median_ns']['default']*1.05+50 for r in rows)]
    return min(eligible,key=lambda k:(scores[k],len(MODES[k]),k)) if eligible else 'default'
def holdout_guard(rows,selected):
    if selected=='default':return True
    return (score(rows,selected)<=0.95 and
            statistics.median(r['median_ns']['default']-r['median_ns'][selected] for r in rows)>=50 and
            all(r['median_ns'][selected]<=r['median_ns']['default']*1.05+50 for r in rows))
def shortlist(rows,modes,limit=4):
    if limit<1:raise ValueError('shortlist limit')
    candidates=[k for k in modes if k!='default']
    ranked=sorted(candidates,key=lambda k:(score(rows,k),len(MODES[k]),k))
    chosen=list(ranked[:limit])
    for row in rows:
        if candidates:
            best=min(candidates,key=lambda k:(row['median_ns'][k],len(MODES[k]),k))
            if best not in chosen:chosen.append(best)
    return ['default',*chosen]
def train(compiler,source,inputs,out,reps=21,hold_reps=31,strategy='race'):
    if strategy not in ('race','exhaustive'):raise ValueError('unknown training strategy')
    compiler=pathlib.Path(compiler).resolve();source=pathlib.Path(source).resolve()
    if not 9<=reps<=201 or not 9<=hold_reps<=201:raise ValueError('sample range 9–201')
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    identity={'compiler_sha256':digest(compiler),'source_sha256':digest(source),'host':host()}
    tr,ho=corpus(inputs)
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);ref=p/'ref';build(compiler,source,ref,('--no-opt',))
        bins={};hashes={};representatives={};alias={}
        for label,flags in MODES.items():
            exe=p/label;build(compiler,source,exe,('--bench-kernel',*flags))
            hashes[label]=digest(exe);bins[label]=exe
            if hashes[label] not in representatives:representatives[hashes[label]]=label
            alias[label]=representatives[hashes[label]]
        # Verify all candidate variants on training inputs. Identical bytes
        # share samples rather than competing against their own noise.
        truth=[run(ref,x,False) for x in tr]
        unique={k:bins[k] for k in representatives.values()}
        for exe in unique.values():
            for data,answer in zip(tr,truth):run(exe,data,True,answer)
        screen=[];finalists=list(unique);screen_reps=0
        # Worst-case finalist count is default + four aggregate + one per input.
        # Skip racing when its worst-case launch budget cannot beat exhaustive.
        if strategy=='race' and 8*len(unique)+(reps+3)*(5+len(tr))<(reps+3)*len(unique):
            screen_reps=5
            screen=measure(unique,tr,truth,screen_reps,57001)
            finalists=shortlist(screen,unique)
        confirmed={k:unique[k] for k in finalists}
        rows=measure(confirmed,tr,truth,reps,33033)
        scores={k:score(rows,k) for k in confirmed}
        selected=select_training(rows,confirmed,scores)
        selected_launches=len(tr)*((screen_reps+3)*len(unique) if screen_reps else 0)+len(tr)*(reps+3)*len(confirmed)
        exhaustive_launches=len(tr)*(reps+3)*len(unique)
        assert selected_launches<=exhaustive_launches
        # Freeze selection before evaluating the disjoint holdout split.
        held_truth=[run(ref,x,False) for x in ho]
        selected_bins={'default':bins['default']}
        if selected!='default':selected_bins[selected]=bins[selected]
        held=measure(selected_bins,ho,held_truth,hold_reps,33034)
        accepted=holdout_guard(held,selected)
        approved=selected if accepted else 'default'
        ordinary=p/'ordinary';build(compiler,source,ordinary,MODES[approved])
        for data,answer in zip(ho,held_truth):run(ordinary,data,False,answer)
        if identity['compiler_sha256']!=digest(compiler) or identity['source_sha256']!=digest(source):raise ValueError('input identity changed during training')
        report={'schema':9,'search':'521 bounded combinations','strategy':strategy,'screen_reps':screen_reps,'screen':screen,'finalists':finalists,'unique_timed_binaries':len(unique),'training_timed_launches':selected_launches,'exhaustive_timed_launches':exhaustive_launches,'ordinary_sha256':digest(ordinary),'head':os.getenv('EXPECTED','local'),**identity,
                'corpus_sha256':digest(inputs),'candidate_flags':{k:list(v) for k,v in MODES.items()},
                'timed_binary_sha256':hashes,'byte_identical_aliases':alias,
                'training_reps':reps,'holdout_reps':hold_reps,'training':rows,'training_scores':scores,
                'selected_before_holdout':selected,'holdout':held,'holdout_guard_pass':accepted,
                'approved_mode':approved,'approved_flags':list(MODES[approved]),
                'method':'CLOCK_MONOTONIC_RAW body medians, paired shuffled fresh processes, 3 warmups per split input; threshold 5% and 50ns; holdout requires same minimum gain and per-input guard; only rejects, never retunes'}
    with pathlib.Path(out).open('x') as f:json.dump(report,f,indent=2)
    return report
def apply(compiler,source,profile,out):
    compiler=pathlib.Path(compiler).resolve();source=pathlib.Path(source).resolve()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    o=json.loads(pathlib.Path(profile).read_text())
    if o.get('schema')!=9 or o.get('compiler_sha256')!=digest(compiler) or o.get('source_sha256')!=digest(source) or o.get('host')!=host():
        raise ValueError('profile identity mismatch: retrain on current source/compiler/host')
    mode=o.get('approved_mode')
    if mode not in MODES or o.get('approved_flags')!=list(MODES[mode]):raise ValueError('unknown profile mode')
    if mode!='default' and (o.get('holdout_guard_pass') is not True or o.get('selected_before_holdout')!=mode):raise ValueError('unapproved profile')
    # Production-shaped output: no instrumentation, no arbitrary flags.
    out=pathlib.Path(out).absolute()
    if out.exists() or out.is_symlink():raise FileExistsError(out)
    # Stage locally, verify exact ordinary output, publish without overwrite.
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged=pathlib.Path(tmp)/'output'
        build(compiler,source,staged,MODES[mode])
        if digest(staged)!=o.get('ordinary_sha256'):raise ValueError('ordinary binary identity mismatch')
        if o['compiler_sha256']!=digest(compiler) or o['source_sha256']!=digest(source):raise ValueError('input identity changed during apply')
        os.link(staged,out)
def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='action',required=True)
    for name in ('train','apply'):
        sp=sub.add_parser(name);sp.add_argument('--compiler',required=True);sp.add_argument('--source',required=True);sp.add_argument('--out',required=True)
        if name=='train':
            sp.add_argument('--corpus',required=True);sp.add_argument('--reps',type=int,default=21);sp.add_argument('--hold-reps',type=int,default=31);sp.add_argument('--strategy',choices=('race','exhaustive'),default='race')
        else:sp.add_argument('--profile',required=True)
    a=ap.parse_args()
    if a.action=='train':
        o=train(a.compiler,a.source,a.corpus,a.out,a.reps,a.hold_reps,a.strategy)
        print(json.dumps({k:o[k] for k in ('selected_before_holdout','holdout_guard_pass','approved_mode','training_scores')}))
    else:apply(a.compiler,a.source,a.profile,a.out)
if __name__=='__main__':main()
