"""Strict per-workload 5x acceptance. No rounding, averaging or subtraction."""
RIVALS=('gcc','clang','g++','clang++','rustc')
def compare(results,include_compile=False):
    out={}
    metrics=('body_ns','process_ns')+ (('compile_ns',) if include_compile else ())
    if 'native_process_ns' in results['Firin auto']:metrics+=('native_process_ns',)
    for metric in metrics:
        actual=results['Firin auto'][metric]['median']
        rival=min(RIVALS,key=lambda k:results[k][metric]['median'])
        best=results[rival][metric]['median']
        if actual<=0 or best<=0:raise ValueError('nonpositive measurement')
        out[metric]={'best_rival':rival,'rival_ns':best,'firin_ns':actual,'target_ns':best/5,
                     'speedup':best/actual,'additional_speedup_needed':max(1,5*actual/best),
                     'pass':5*actual<=best,'rivals':{k:{'rival_ns':results[k][metric]['median'],'speedup':results[k][metric]['median']/actual,'pass':5*actual<=results[k][metric]['median']} for k in RIVALS}}
    return out
def aggregate(cases):
    work=[v for k,v in cases.items() if k!='empty']
    if not work:raise ValueError('no workloads')
    rows=[v['goal'] for w in work for v in w['size_results'].values()]
    if len(rows)!=3*len(work):raise ValueError('missing final size')
    body=sum(x['body_ns']['pass'] for x in rows)
    process=sum(x['process_ns']['pass'] for x in rows)
    compile_count=sum(w['fivefold']['compile_ns']['pass'] for w in work)
    guard=all(w['tuned_regression_guard'] for w in work)
    return {'required_speedup':5,'timed_cases':len(rows),'body_pass':body,'process_pass':process,
            'compile_pass':compile_count,'compile_cases':len(work),'auto_guard_pass':guard,
            'runtime_gate':'PASS' if body==len(rows) and process==len(rows) and guard else 'NO-GO',
            'compile_gate':'PASS' if compile_count==len(work) else 'NO-GO'}
