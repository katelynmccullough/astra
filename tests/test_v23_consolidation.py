import unittest
from fleet import distributed_plan
from model import validate_points

def site(id,lon):return {'id':id,'lat':28.,'lon':lon}
class ConsolidationTests(unittest.TestCase):
    def test_shared_midpoint_wins_tie(self):
        points=validate_points([{'lat':28.,'lon':lon,'priority':'red'} for lon in (-82.02,-81.98)])
        sites=[site('A',-82.02),site('B',-81.98),site('M',-82.)]
        out=distributed_plan(points,sites,2,0,True,1)
        self.assertEqual(out['selected']['reduced_weight'],10)
        self.assertEqual({x['base'] for x in out['selected']['deployments']},{'M'})
    def test_cap_tradeoff_and_shared_scenarios(self):
        points=validate_points([{'lat':28.,'lon':lon,'priority':'red'} for lon in (-82.,-81.8,-81.6)])
        sites=[site('A',-82.),site('B',-81.8),site('C',-81.6)]
        out=distributed_plan(points,sites,3,0,True,2,max_sites=2)
        self.assertEqual(out['selected']['reduced_weight'],10)
        self.assertEqual(out['consolidation']['unrestricted_weight'],15)
        self.assertEqual(out['consolidation']['unrestricted_sites'],3)
        self.assertLessEqual(len({x['base'] for x in out['selected']['deployments']}),2)
        self.assertLessEqual(len({x['base'] for x in out['selected']['assignments']+out['selected']['nominal_assignments']}),2)
    def test_required_cap_never_relaxed(self):
        points=validate_points([{'lat':28.,'lon':lon,'priority':'red'} for lon in (-82.,-81.8)])
        out=distributed_plan(points,[site('A',-82.),site('B',-81.8)],2,0,True,1,require_all=True,max_sites=1)
        self.assertFalse(out['full_coverage_met']);self.assertEqual(out['consolidation']['used_sites'],1)
        self.assertEqual(out['consolidation']['unrestricted_count'],2)
    def test_invalid_limit_and_empty(self):
        points=validate_points([{'lat':28.,'lon':-82.,'priority':'red'}])
        with self.assertRaises(ValueError):distributed_plan(points,[site('A',-82.)],1,0,True,1,max_sites=True)
        out=distributed_plan(points,[],1,0,True,1,max_sites=3);self.assertEqual(out['consolidation']['used_sites'],0)
if __name__=='__main__':unittest.main()
