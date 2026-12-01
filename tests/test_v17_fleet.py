import unittest
from collections import Counter
from fleet import distributed_plan, solve
from model import validate_points, distance, radius, PROFILES, FACTORS

def site(i,lon):return {'id':i,'lat':28.,'lon':lon}
class DistributedTests(unittest.TestCase):
    def test_separate_sites_for_same_aircraft_type(self):
        points=validate_points([{'lat':28.01,'lon':-82.,'priority':'red'},{'lat':28.01,'lon':-81.8,'priority':'red'}])
        r=distributed_plan(points,[site('A',-82),site('B',-81.8)],2,0,True,1)
        self.assertEqual(r['baseline']['single_site_pair_weight'],5)
        self.assertEqual(r['selected']['reduced_weight'],10)
        self.assertEqual({d['base'] for d in r['selected']['deployments']},{'A','B'})
    def test_rounds_reuse_fleet_without_relocating(self):
        points=validate_points([{'lat':28.01+i*.001,'lon':-82.,'priority':'red'} for i in range(3)])
        r=distributed_plan(points,[site('A',-82)],1,0,True,3)
        self.assertEqual(r['selected']['reduced_weight'],15)
        self.assertEqual(r['selected']['deployments'],[{'aircraft':'jetson','base':'A','count':1}])
        self.assertEqual(r['baseline']['single_round_distributed_count'],1)
    def test_reachability_gap_and_capacity_ceiling(self):
        points=validate_points([{'lat':28.01,'lon':-82.,'priority':'red'},{'lat':28.02,'lon':-82.,'priority':'yellow'},{'lat':28.01,'lon':-81.5,'priority':'red'}])
        r=distributed_plan(points,[site('A',-82)],1,0,True,1)
        self.assertEqual(r['diagnostics']['out_of_range'],['P03']);self.assertEqual(r['diagnostics']['capacity_or_distribution_gap'],['P02']);self.assertEqual(r['diagnostics']['reachable_weight'],8);self.assertEqual(r['diagnostics']['capacity_weight'],5)
    def test_shared_deployments_and_fleet_limits(self):
        points=validate_points([{'lat':28.01+i*.002,'lon':lon,'priority':p} for lon in (-82.,-81.8,-81.6) for i,p in enumerate(('red','yellow','green'))])
        sites=[site('A',-82),site('B',-81.8),site('C',-81.6)]
        p=distributed_plan(points,sites,2,3,True,2)['selected']; deploy={(x['aircraft'],x['base']):x['count'] for x in p['deployments']}
        self.assertEqual(p['reduced_weight'],26) # three clusters need six aircraft for all nine checks in two rounds
        for kind,cap in [('jetson',2),('uas',3)]:self.assertLessEqual(sum(n for (t,_),n in deploy.items() if t==kind),cap)
        for f,aa in zip(FACTORS,[p['assignments'],p['nominal_assignments']]):
            self.assertEqual(len({x['point'] for x in aa}),len(aa)); c=Counter((x['aircraft'],x['base']) for x in aa)
            for key,n in c.items():self.assertLessEqual(n,deploy[key]*2)
            for x in aa:
                q=next(z for z in points if z['id']==x['point']);s=next(z for z in sites if z['id']==x['base']);self.assertLessEqual(distance(q,s),radius(PROFILES[x['aircraft']])*f+1e-8)
    def test_invalid_rounds_and_zero_reach(self):
        p=validate_points([{'lat':29.,'lon':-82.,'priority':'red'}]);a=[site('A',-82)]
        with self.assertRaises(ValueError):distributed_plan(p,a,1,1,True,0)
        with self.assertRaises(ValueError):distributed_plan(p,a,1,1,True,True)
        r=distributed_plan(p,a,1,1,True,2);self.assertEqual(r['selected']['deployments'],[]);self.assertEqual(r['selected']['assignments'],[]);self.assertIsNone(r['selected']['hq'])
if __name__=='__main__':unittest.main()
