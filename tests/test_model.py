import itertools, unittest
from model import validate_points, optimize, allocation, distance, radius, PROFILES
from research import parse_result
class Tests(unittest.TestCase):
    def setUp(self):
        self.a={'id':'A','lat':28.0,'lon':-82.0,'name':'A','city':'Florida','source':'https://example.org'}
        self.b={**self.a,'id':'B','lon':-82.12}
        self.points=validate_points([{'lat':28.01,'lon':-82.,'priority':'red'},{'lat':28.02,'lon':-82.,'priority':'yellow'},{'lat':28.01,'lon':-82.12,'priority':'green'}])
    def test_dp_matches_exhaustive(self):
        score,assigned=allocation(self.points,1,1,self.a,self.b,.8)
        values=[]
        for choice in itertools.product([0,1,2],repeat=len(self.points)):
            if choice.count(1)>1 or choice.count(2)>1:continue
            if any(c and distance(p,self.a if c==1 else self.b)>radius(PROFILES['jetson' if c==1 else 'uas'])*.8 for p,c in zip(self.points,choice)):continue
            values.append(sum(p['weight'] for p,c in zip(self.points,choice) if c))
        self.assertEqual(score[0],max(values));self.assertEqual(len(assigned),len(set(a['point'] for a in assigned)))
    def test_priority_and_robust(self):
        plan=optimize(self.points,[self.a,self.b],1,1,True)
        self.assertGreaterEqual(plan['selected']['nominal_weight'],plan['selected']['reduced_weight']);self.assertEqual(plan['evaluated'],4)
        self.assertIn('P01',[a['point'] for a in plan['selected']['assignments']])
    def test_gate(self):
        with self.assertRaises(ValueError):optimize(self.points,[self.a],1,1,False)
        with self.assertRaises(ValueError):validate_points([{'lat':float('nan'),'lon':-82,'priority':'red'}])
    def test_research_validates_catalog_and_sources(self):
        p={'candidates':[{'content':{'parts':[{'text':'{"sites":[{"id":"A","note":"Public facility description"},{"id":"FAKE","note":"invented"}]}'}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.org/a','title':'Example'}}]}}]}
        r=parse_result(p,[self.a]);self.assertEqual([x['id'] for x in r['sites']],['A']);self.assertEqual(r['sites'][0]['lat'],28.)
        del p['candidates'][0]['groundingMetadata']
        with self.assertRaises(ValueError):parse_result(p,[self.a])
    def test_hq_none_when_unreachable(self):
        p=validate_points([{'lat':29.,'lon':-81.,'priority':'red'}]);r=optimize(p,[self.a],1,1,True);self.assertEqual(r['selected']['assignments'],[]);self.assertIsNone(r['selected']['hq'])
if __name__=='__main__':unittest.main()
