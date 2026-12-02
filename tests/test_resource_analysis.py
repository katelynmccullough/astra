import unittest
from aircraft_library import PROFILES
from fleet_v4 import distributed
from resource_analysis import analyze

def caps(**kw):return {k:kw.get(k,0) for k in PROFILES}
def point(i,lat=28.,lon=-82.,kind='hospital'):return {'id':str(i),'lat':lat,'lon':lon,'weight':5,'task_kind':kind}
def site(i,lat=28.,lon=-82.,kind='airport'):return {'id':str(i),'lat':lat,'lon':lon,'type':kind}
class ResourceAnalysisTests(unittest.TestCase):
    def test_exact_minimum_additions(self):
        ps=[point(i,28.+i*.0001) for i in range(7)];ss=[site('A')];c=caps(helicopter=1);p=distributed(ps,ss,c,2)
        q=analyze(ps,ss,c,2,1,p['selected']);self.assertEqual(q['max_count']['count'],2);self.assertEqual(q['slot_lower_bound'],3);self.assertEqual(q['full_coverage']['count'],7);self.assertEqual(sum(q['full_coverage']['additional'].values()),3);self.assertEqual(q['full_coverage']['bases'],1)
    def test_short_range_gap(self):
        ps=[point(1,28.5)];ss=[site('A')];c=caps(jetson=1,uas=2);p=distributed(ps,ss,c,3)
        q=analyze(ps,ss,c,3,None,p['selected']);self.assertEqual(q['slot_lower_bound'],0);self.assertEqual(q['max_count']['count'],0);self.assertEqual(sum(q['full_coverage']['additional'].values()),1);self.assertEqual(q['full_coverage']['additional']['helicopter']+q['full_coverage']['additional']['plane'],1)
    def test_base_limit_not_bypassed(self):
        ps=[point(1,25.),point(2,30.)];ss=[site('A',25.),site('B',30.)];c=caps(helicopter=2);p=distributed(ps,ss,c,1,max_sites=1)
        q=analyze(ps,ss,c,1,1,p['selected']);self.assertEqual(q['max_count']['count'],1);self.assertEqual(q['full_coverage']['status'],'infeasible')
    def test_already_full(self):
        ps=[point(1)];ss=[site('A')];c=caps(helicopter=1);p=distributed(ps,ss,c,1)
        q=analyze(ps,ss,c,1,None,p['selected']);self.assertEqual(sum(q['full_coverage']['additional'].values()),0)
    def test_no_sites(self):
        ps=[point(1)];c=caps(helicopter=1);p=distributed(ps,[],c,1)
        q=analyze(ps,[],c,1,None,p['selected']);self.assertEqual(q['max_count']['count'],0);self.assertEqual(q['full_coverage']['status'],'infeasible')
    def test_count_first_differs_from_hospital_first(self):
        ps=[point(1,25.),point(2,30.,kind='bridge'),point(3,30.01,kind='bridge')];ss=[site('A',25.),site('B',30.)];c=caps(helicopter=1);p=distributed(ps,ss,c,2)
        q=analyze(ps,ss,c,2,None,p['selected']);self.assertEqual(q['assigned'],1);self.assertEqual(q['max_count']['count'],2);self.assertEqual(sum(q['full_coverage']['additional'].values()),1)
