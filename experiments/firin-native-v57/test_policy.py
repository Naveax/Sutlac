from profile_select import MODES,shortlist,score,select_training,holdout_guard
def main():
    assert len(MODES)==507 and len(set(MODES.values()))==507
    names=list(MODES)[:9]
    rows=[{'median_ns':dict(zip(names,[1000,700,750,800,850,900,100,950,990]))},
          {'median_ns':dict(zip(names,[1000,700,750,800,850,900,999,50,990]))},
          {'median_ns':dict(zip(names,[1000,700,750,800,850,900,999,950,30]))}]
    candidates=shortlist(rows,names,2)
    assert candidates[0]=='default' and len(candidates)==len(set(candidates))
    assert all(names[i] in candidates for i in (6,7,8))
    assert candidates==shortlist(rows,names,2)
    assert shortlist([{'median_ns':{'default':1000}}],['default'])==['default']
    scores={k:score(rows,k) for k in candidates}
    selected=select_training(rows,candidates,scores)
    assert selected in candidates
    assert holdout_guard([{'median_ns':{'default':1000,selected:2000}}],selected)==(selected=='default')
    print('V57_POLICY PASS')
if __name__=='__main__':main()
