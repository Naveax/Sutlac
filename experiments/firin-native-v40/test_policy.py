"""Deterministic selection-space and policy tests (no hosted timing claims)."""
import itertools
from profile_select import MODES,CORE,EXTRA,NEW,score,select_training,holdout_guard
def main():
    assert len(MODES)==210
    sets={frozenset(v) for v in MODES.values()}
    assert len(sets)==210
    for k in range(5):
        for group in itertools.combinations(NEW,k):
            assert frozenset('--no-'+x for x in group) in sets
    for x in CORE+EXTRA:
        for y in NEW:
            assert frozenset(('--no-'+x,'--no-'+y)) in sets
    combo='stream-live+pair-loop'
    rows=[{'median_ns':{'default':1000,'stream-live':950,'pair-loop':925,combo:750}} for _ in range(3)]
    scores={k:score(rows,k) for k in rows[0]['median_ns']}
    assert select_training(rows,scores,scores)==combo
    assert holdout_guard(rows,combo)
    rows[-1]['median_ns'][combo]=1200
    assert not holdout_guard(rows,combo)
    print('PASS V40 bounded mode space and independent guard policy')
if __name__=='__main__':main()
