"""Negative controls for the strict offline aggregator."""
import json,pathlib,tempfile,unittest
from aggregate import aggregate,load,median,score,METRICS,RIVALS
def sample(n,metric):
    return {'raw':[n]*METRICS[metric],'min':n,'max':n,'median':n,'p95':n,'p99':n,'mad':0}
class TestAggregate(unittest.TestCase):
    def test_exact_threshold(self):
        for metric in METRICS:
            results={k:{metric:sample(500,metric)} for k in RIVALS}
            results['Firin auto']={metric:sample(100,metric)}
            self.assertTrue(score(results,metric)['pass'])
            results['rustc'][metric]=sample(499,metric)
            s=score(results,metric)
            self.assertFalse(s['pass']);self.assertEqual(s['best_rival'],'rustc')
            self.assertTrue(s['rivals']['gcc']['pass'])
    def test_invalid_statistics(self):
        for metric in METRICS:
            for field in ('median','min','max','p95','p99','mad'):
                x=sample(100,metric);x[field]+=1
                with self.assertRaises(ValueError):median(x,metric)
            x=sample(100,metric);x['raw'].pop()
            with self.assertRaises(ValueError):median(x,metric)
            x=sample(100,metric);x['raw'][0]=True
            with self.assertRaises(ValueError):median(x,metric)
    def test_artifact_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t);head='a'*40
            with self.assertRaisesRegex(ValueError,'missing or unexpected'):aggregate(root,head)
            for d in ('one','two'):
                p=root/d;p.mkdir()
                (p/'gf2_report.json').write_text(json.dumps({'head':head,'bootstrap':'gcc','host':{'machine':'x86_64','affinity':[0],'cpu':'synthetic'}}))
            with self.assertRaisesRegex(ValueError,'duplicate artifact'):aggregate(root,head)
            (root/'one'/'gf2_report.json').write_text(json.dumps({'head':'b'*40,'bootstrap':'gcc'}))
            with self.assertRaisesRegex(ValueError,'report head mismatch'):aggregate(root,head)
    def test_json_rejects_duplicate_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'a.json'
            for s in ('{"head":1,"head":2}','{"x":NaN}','{"x":Infinity}'):
                p.write_text(s)
                with self.assertRaises(ValueError):load(p)
if __name__=='__main__':unittest.main(verbosity=2)
