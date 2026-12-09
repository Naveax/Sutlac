"""Hosted V33 training/holdout and profile-application acceptance."""
import json,os,pathlib,random,struct,subprocess,tempfile
from profile_select import train,apply,pack,run,MODES,score,select_training,holdout_guard
R=pathlib.Path(__file__).resolve().parent
P=R.parent/'firin-native-v32'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def fixture(name):
    if name in ('array','array_state'):return (R.parent/'firin-native-v16'/(name+'.stc')).read_text(),0
    prefix='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\n'
    body={
        'repeated':'set t=(a*b)+((a*b)^t)\nset a=a+1\n',
        'invariant':'set t=(t^(a*b))*3+i\n',
        'super45':'set t=(t^a)*45+i\n',
        'super81':'set t=(t^a)*81+i\n',
        'register':'set t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\n',
    }[name]
    return prefix+'while i<n\n'+body+'set i=i+1\nend\nwrite64 t\nexit 0\n',2
def policy_tests():
    assert len(MODES)==155
    assert sum(len(v)==2 for v in MODES.values())==45
    combo='super+schedule'
    rows=[{'median_ns':{'default':1000,'super':900,'schedule':950,combo:750}} for _ in range(3)]
    scores={k:score(rows,k) for k in rows[0]['median_ns']}
    assert select_training(rows,scores,scores)==combo
    assert holdout_guard(rows,combo)
    rows[-1]['median_ns'][combo]=1200
    assert not holdout_guard(rows,combo)
    rows=[{'median_ns':{'default':1000,combo:970}} for _ in range(3)]
    assert not holdout_guard(rows,combo)
    assert select_training(rows,('default',combo),{k:score(rows,k) for k in ('default',combo)})=='default'
def main():
    policy_tests()
    rng=random.Random(33033);reports={}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin'
        subprocess.run([os.environ.get('CC','gcc'),*FLAGS,P/'firin_v32.c','-o',c],check=True)
        for name in ('array','array_state','repeated','invariant','super45','super81','register'):
            src=p/(name+'.stc');s,argc=fixture(name);src.write_text(s)
            split={label:[[n,*[rng.getrandbits(64) for _ in range(argc)]] for n in ns] for label,ns in [('train',(257,4096,12000)),('holdout',(17,7001,20000))]}
            corp=p/(name+'-corpus.json');corp.write_text(json.dumps(split));prof=R/(name+'_profile.json')
            o=train(c,src,corp,prof,15,31);assert len(o['candidate_flags'])==155;exe=p/(name+'-approved');ref=p/(name+'-ref')
            apply(c,src,prof,exe)
            subprocess.run([c,src,'-o',ref,'--no-opt'],check=True)
            for words in split['holdout']+[[0,*([0]*argc)],[1,*([2**64-1]*argc)]]:
                data=pack(words);assert run(exe,data,False)==run(ref,data,False),(name,words)
            # Source identity mismatch must fail before any output is created.
            src.write_text(s+'\n')
            try:apply(c,src,prof,p/'must-not-exist')
            except ValueError:pass
            else:raise AssertionError('stale profile accepted')
            assert not (p/'must-not-exist').exists()
            src.write_text(s)
            # Corrupted/unknown option must fail closed.
            bad=dict(o,approved_mode='unknown',approved_flags=['--no-opt'])
            badpath=p/'bad.json';badpath.write_text(json.dumps(bad))
            try:apply(c,src,badpath,p/'must-not-exist')
            except ValueError:pass
            else:raise AssertionError('invalid mode accepted')
            assert not (p/'must-not-exist').exists()
            bad=dict(o,ordinary_sha256='0'*64);badpath.write_text(json.dumps(bad))
            try:apply(c,src,badpath,p/'must-not-exist')
            except ValueError:pass
            else:raise AssertionError('wrong output digest accepted')
            assert not (p/'must-not-exist').exists()
            reports[name]={'candidate_count':len(o['candidate_flags']),'unique_binaries':len(set(o['timed_binary_sha256'].values())),
                'selected':o['selected_before_holdout'],'approved':o['approved_mode'],
                'holdout_pass':o['holdout_guard_pass'],'scores':o['training_scores'],
                'holdout_ns':[x['median_ns'] for x in o['holdout']]}
            print('PROFILE_CASE '+json.dumps({name:reports[name]}),flush=True)
        # Reject corpus leakage between the training and holdout sets.
        from profile_select import corpus
        bad=p/'overlap.json';bad.write_text(json.dumps({'train':[[1],[2]],'holdout':[[2],[3]]}))
        try:corpus(bad)
        except ValueError:pass
        else:raise AssertionError('overlapping corpus accepted')
    report={'head':os.getenv('EXPECTED','local'),'cases':reports,'application_checks':35,'stale_rejections':7,'invalid_mode_rejections':7,'overlap_rejections':1,'wrong_output_digest_rejections':7,'candidate_builds':1085,'policy_checks':7}
    (R/'profile_summary.json').write_text(json.dumps(report,indent=2))
    print('PROFILE_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()
