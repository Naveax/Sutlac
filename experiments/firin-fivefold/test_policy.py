from goal import compare,aggregate,RIVALS
from profile_select import MODES
def main():
    assert len(MODES)==225 and len({frozenset(x) for x in MODES.values()})==225
    def result(a,b):
        return {k:{m:{'median':a if k=='Firin tuned' else b} for m in ('body_ns','process_ns','compile_ns')} for k in ('Firin tuned',*RIVALS)}
    exact=compare(result(200,1000),True)
    assert all(x['pass'] for x in exact.values())
    miss=compare(result(201,1000),True)
    assert not any(x['pass'] for x in miss.values())
    mixed=result(200,1000);mixed['rustc']['body_ns']['median']=999
    assert not compare(mixed)['body_ns']['pass']
    rows={str(i):{'goal':exact} for i in range(3)}
    case={'size_results':rows,'fivefold':exact,'tuned_regression_guard':True}
    assert aggregate({'array':case})['runtime_gate']=='PASS'
    rows['2']={'goal':miss}
    assert aggregate({'array':case})['runtime_gate']=='NO-GO'
    print('PASS fivefold threshold, fastest rival, per-size gate and profile space')
if __name__=='__main__':main()
