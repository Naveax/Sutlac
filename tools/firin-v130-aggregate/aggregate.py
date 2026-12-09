"""Strict offline aggregate of the frozen V130 preacceptance artifacts.
No reruns, no selection, no inference from CI success.
Usage: python3 aggregate.py --head SHA --input extracted_artifacts --output report.json
"""
import argparse,hashlib,json,math,pathlib,random,re,statistics,sys
OUT=pathlib.Path(__file__).resolve().parents[2]/'experiments'/'firin-native-v130'
R=OUT.parent/'firin-native-v110'
sys.path.insert(0,str(OUT))
sys.path.insert(0,str(R))
from fixtures import NAMES,words_for,sizes
from goal import RIVALS
from profile import PROFILE
METRICS={'body_ns':101,'process_ns':31,'native_process_ns':101,'compile_ns':5}
BASELINES=('Firin default','Firin V109','Firin V99','Firin V89','Firin V80')
BOOTSTRAPS=('gcc','clang')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate JSON key: '+k);d[k]=v
    return d
def load(path):
    return json.loads(path.read_text(),object_pairs_hook=no_duplicates,
                      parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite '+x)))
def median(obj,metric):
    raw=obj['raw'];require(len(raw)==METRICS[metric],metric+' sample count')
    require(all(type(x) is int and x>0 for x in raw),metric+' invalid sample')
    s=sorted(raw);m=statistics.median(s)
    expected={'min':s[0],'median':m,'max':s[-1],'p95':s[math.ceil(.95*len(s))-1],
              'p99':s[math.ceil(.99*len(s))-1],'mad':statistics.median(abs(x-m) for x in s)}
    require(all(obj[k]==v for k,v in expected.items()),metric+' inconsistent statistics')
    return m
def score(results,metric):
    vals={k:median(results[k][metric],metric) for k in ('Firin auto',*RIVALS)}
    a=vals['Firin auto'];best=min(RIVALS,key=vals.__getitem__)
    return {'candidate_ns':a,'best_rival':best,'best_ns':vals[best],
            'speedup':vals[best]/a,'target_ns':vals[best]/5,'pass':5*a<=vals[best],
            'rivals':{k:{'ns':vals[k],'speedup':vals[k]/a,'pass':5*a<=vals[k]} for k in RIVALS}}
def verify_goal(g,s):
    require(type(g['pass']) is bool and g['pass']==s['pass']
            and g['firin_ns']==s['candidate_ns'] and g['rival_ns']==s['best_ns']
            and g['best_rival']==s['best_rival'] and g['target_ns']==s['target_ns']
            and g['speedup']==s['speedup']
            and g['additional_speedup_needed']==max(1,5*s['candidate_ns']/s['best_ns']),
            'reported goal mismatch')
    require(set(g['rivals'])==set(RIVALS),'rival coverage mismatch')
    for k in RIVALS:
        v=g['rivals'][k];w=s['rivals'][k]
        require(type(v['pass']) is bool and v['pass']==w['pass']
                and v['rival_ns']==w['ns'] and v['speedup']==w['speedup'],
                'reported rival mismatch: '+k)
def expected_inputs(case):
    rng=random.Random(35035+case);name=NAMES[case];tr,ho,fin=sizes(name)
    for n in [*tr,*ho]:words_for(name,n,rng)
    return [words_for(name,n,rng) for n in fin]
def verify_hashes(values,root,names):
    require(set(values)==set(names),'source hash coverage')
    for name in names:require(values[name]==sha(root/name),'source hash mismatch: '+name)
def verify_common(report,head):
    require(report['head']==head,'report head mismatch')
    require(report['bootstrap'] in BOOTSTRAPS,'bootstrap mismatch')
    host=report['host'];require(host['machine']=='x86_64' and len(host['affinity'])==1 and bool(host['cpu']),'host/affinity mismatch')
def aggregate(root,head):
    require(re.fullmatch('[0-9a-f]{40}',head) is not None,'full SHA required')
    records={};artifact_hashes={};classical=[];gf=[];regressions=[];hosts={}
    for p in sorted(root.rglob('*.json')):
        if p.name not in ('final_report.json','gf2_report.json'):continue
        report=load(p);verify_common(report,head)
        cc=report['bootstrap'];kind='classical' if p.name=='final_report.json' else 'gf2'
        key=(kind,cc,report['shard'] if kind=='classical' else None)
        require(key not in records,'duplicate artifact '+str(key));records[key]=report
        artifact_hashes[str(p.relative_to(root))]=sha(p);hosts[str(key)]=report['host']
    expected_keys={('classical',c,s) for c in BOOTSTRAPS for s in range(6)}|{('gf2',c,None) for c in BOOTSTRAPS}
    require(set(records)==expected_keys,'missing or unexpected reports: '+str(expected_keys.symmetric_difference(records)))
    frozen=load(R.parent/'firin-native-v116'/'frozen_v110_gf2_inputs.json')['rows']
    require(len(frozen)==15 and len({x['n'] for x in frozen})==15,'frozen GF2 coverage')
    fby={x['n']:x for x in frozen};checks=0
    source=sha(R.parent/'firin-native-v116'/'firin_v116.c')
    v109=sha(R.parent/'firin-native-v109'/'firin_v109.c')
    profile_hash=sha(OUT/'profile.py')
    gf_refs=[]; classical_checksums={}
    for (kind,cc,shard),report in records.items():
        checks+=report['checks']
        if kind=='classical':
            require(report['shards']==6 and report['external_profile_training_ns']==0,'classical training/shard mismatch')
            require(report['compiler_source_sha256']==source and report['v109_source_sha256']==v109 and report['profile_sha256']==profile_hash,'compiler/profile hash mismatch')
            verify_hashes(report['source_hashes'],R,('reference.c','reference.rs','fixtures.py','final_bench.py','support.py','goal.py','launch.c','native_launch.py'))
            verify_hashes(report['preacceptance_source_hashes'],OUT,('final_bench.py','profile.py','v117_native.py'))
            cases={i:n for i,n in enumerate(NAMES) if i%6==shard}
            require(set(report['cases'])==set(cases.values()),'classical case coverage')
            require(report['checks']==156*len(cases)+36*sum(n.startswith('simd_') for n in cases.values()),'classical correctness count')
            for i,name in cases.items():
                row=report['cases'][name];final=expected_inputs(i)
                require(row['flags']==PROFILE and row['training_ns']==0 and row['training_timed_launches']==0,'profile changed')
                require(row['final_inputs']==final and row['timed_input']==final[-2],'final inputs changed: '+name)
                vals=[final[-2]] if name=='empty' else final[-3:]
                require(set(row['size_results'])=={str(v[0]) for v in vals},'size coverage '+name)
                require(re.fullmatch('[0-9a-f]{16}',row['checksum']) is not None,'checksum format')
                for v in vals:
                    n=str(v[0]);data=row['size_results'][n]
                    require(data['input']==v,'scored input changed')
                    require(re.fullmatch('[0-9a-f]{16}',data['checksum']) is not None,'size checksum format')
                    key=(name,n);prior=classical_checksums.setdefault(key,data['checksum'])
                    require(prior==data['checksum'],'cross-bootstrap checksum mismatch: '+name+'/'+n)
                    if n==str(final[-2][0]):
                        require(row['checksum']==data['checksum'],'primary checksum mismatch')
                        for label,metrics in data['results'].items():
                            for metric,stat in metrics.items():require(row['results'][label][metric]==stat,'primary raw mismatch')
                    results=data['results'];scores={m:score(results,m) for m in METRICS if m!='compile_ns'}
                    for m,s in scores.items():
                        verify_goal(data['goal'][m],s)
                    a=scores['body_ns']['candidate_ns'];guard={}
                    for baseline in BASELINES:
                        b=median(results[baseline]['body_ns'],'body_ns')
                        guard[baseline]=a<=b*1.05+50
                        if not guard[baseline] and name!='empty':regressions.append({'bootstrap':cc,'case':name,'n':n,'baseline':baseline,'baseline_ns':b,'candidate_ns':a,'ratio':a/b,'input':v})
                    if name!='empty':classical.append({'bootstrap':cc,'case':name,'n':n,'input':v,'checksum':data['checksum'],'scores':scores,'guard':guard})
                comp=score(row['results'],'compile_ns')
                verify_goal(row['fivefold']['compile_ns'],comp)
                if name!='empty':
                    for entry in classical:
                        if entry['bootstrap']==cc and entry['case']==name and entry['n']==str(final[-2][0]):entry['compile']=comp
        else:
            require(report['training_ns']==0 and report['flags']==PROFILE and report['checks']==240,'GF2 correctness/profile mismatch')
            hashes=report['source_hashes'];require(hashes['compiler']==source and hashes['v109']==v109 and hashes['profile']==profile_hash,'GF2 compiler/profile hash mismatch')
            gf_refs.append(tuple(hashes[k] for k in ('c','rust','stc')))
            require(len(report['rows'])==15 and {v['n'] for v in report['rows']}==set(fby),'GF2 case coverage')
            for row in report['rows']:
                frozen_row=fby[row['n']]
                require(row['input']==frozen_row['input'] and row['checksum']==frozen_row['checksum'],'GF2 frozen input/checksum mismatch')
                scores={m:score(row['results'],m) for m in METRICS}
                for m,s in scores.items():
                    verify_goal(row['goal'][m],s)
                gf.append({'bootstrap':cc,'n':row['n'],'input':row['input'],'checksum':row['checksum'],'scores':scores})
    require(len(set(gf_refs))==1,'GF2 rival source mismatch across bootstraps')
    require(len(classical)==774 and len(gf)==30,'final workload coverage')
    require(len(classical_checksums)==388,'unique classical checksum coverage')
    compiled=[x['compile'] for x in classical if 'compile' in x];require(len(compiled)==258,'classical compile coverage')
    def summary(rows):
        require(bool(rows),'empty score set')
        return {'pass':sum(x['pass'] for x in rows),'total':len(rows),'min_speedup':min(x['speedup'] for x in rows),'median_speedup':statistics.median(x['speedup'] for x in rows),'per_rival':{k:sum(x['rivals'][k]['pass'] for x in rows) for k in RIVALS}}
    results={'classical':{m:summary([x['scores'][m] for x in classical]) for m in METRICS if m!='compile_ns'},'gf2':{m:summary([x['scores'][m] for x in gf]) for m in METRICS}}
    results['classical']['compile_ns']=summary(compiled)
    total=sum(v['total'] for group in results.values() for v in group.values())
    accepted=sum(v['pass'] for group in results.values() for v in group.values())
    require(total==2700,'acceptance ledger coverage')
    passes=accepted==total
    return {'head':head,'profile':PROFILE,'artifact_hashes':artifact_hashes,'hosts':hosts,'checks':checks,'coverage':{'artifacts':14,'classical':774,'gf2':30,'compile_classical':258},'results':results,'ledger':{'accepted':accepted,'total':total,'open':total-accepted},'regressions':regressions,'gate':'PASS' if passes and not regressions else 'NO-GO','classical_rows':classical,'gf2_rows':gf,'gf2_reference_hashes':list(gf_refs[0]),'classical_checksum_count':len(classical_checksums)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--head',required=True);p.add_argument('--input',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
    report=aggregate(a.input,a.head)
    a.output.write_text(json.dumps(report,indent=2))
    print(json.dumps({k:report[k] for k in ('head','coverage','checks','results','gate')},indent=2))
if __name__=='__main__':main()
