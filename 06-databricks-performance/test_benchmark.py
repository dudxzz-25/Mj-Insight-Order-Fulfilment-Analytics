import unittest
from benchmark import summarize

def row(phase,i,ms,cache="warm"):
    return dict(phase=phase,workload="synthetic test only",cache_state=cache,concurrency=1,trial=str(i),elapsed_ms=ms)
class BenchmarkTests(unittest.TestCase):
    def test_matched_p95(self):
        rs=[row(p,i,i*m) for p,m in [("before",100),("after",50)] for i in range(1,21)]
        r=summarize(rs)[0]
        self.assertEqual(r[3:],(20,1050,525,1900,950,50,"20_OR_MORE"))
    def test_unmatched(self):
        with self.assertRaises(ValueError):summarize([row("before",1,20),row("after",2,10)])
    def test_duplicate(self):
        with self.assertRaises(ValueError):summarize([row("before",1,20)]*2)
    def test_invalid(self):
        with self.assertRaises(ValueError):summarize([row("before",1,"nan")])
    def test_empty(self):
        with self.assertRaises(ValueError):summarize([])
    def test_cold_warm_separate(self):
        rows=[row(p,1,ms,c) for c,ms in [("cold",200),("warm",100)] for p in ["before","after"]]
        self.assertEqual(len(summarize(rows)),2)
        self.assertTrue(all(r[-1]=="LOW_SAMPLE" for r in summarize(rows)))
if __name__=="__main__":unittest.main(verbosity=2)
