import unittest
from unittest.mock import patch
from app import Workspace
from model import PROFILES as OLD, validate_points
from fleet import distributed_plan
from storm_replay import replay, tier, screen, critical_targets, PROFILES
from plan_pdf import build_pdf

# Synthetic institutional references for software regression only.
class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.w=Workspace()
        self.w.airports=[{'id':'TESTA','name':'Synthetic green reference A','city':'North Florida','lat':29.5,'lon':-82.5}, {'id':'TESTB','name':'Synthetic green reference B','city':'South Florida','lat':26.073,'lon':-80.153}, {'id':'BAD','name':'Synthetic red reference','city':'Lee County','lat':26.45,'lon':-82.11}]
        self.body={'mode':'catalog','study_region':'milton_replay','points':[],'jetson':3,'uas':4,'rounds':3,'suitable':True,'max_sites':3}
    def test_track_counties_and_zone_policy(self):
        r=replay(self.w.counties)
        self.assertEqual(len(r['track']),8);self.assertEqual(r['track'][5]['wind_kt'],100)
        self.assertEqual(sum(x['tier']=='red' for x in r['areas']),7)
        self.assertEqual(sum(x['tier']=='yellow' for x in r['areas']),27)
        self.assertEqual(tier('Lee County'),'red');self.assertEqual(len(r['points']),0);self.assertEqual(len(r['research_samples']),7)
        eligible,excluded=screen(self.w.airports,self.w.counties)
        self.assertEqual({s['id'] for s in eligible},{'TESTA','TESTB'});self.assertEqual(excluded[0]['id'],'BAD')
    def test_critical_target_requires_address_and_red_zone(self):
        a={'name':'Synthetic test hospital','type':'hospital','locality':'Lee','note':'Test only','address':'test','address_sources':[{'url':'https://example.com'}]}
        lead=[a,{**a,'name':'Uncited','address_sources':[]},{**a,'name':'Green zone','address':'green'}]
        out,audit=critical_targets(lead,[],self.w.counties,lambda address:{'lat':26.45,'lon':-82.11} if address=='test' else {'lat':29.5,'lon':-82.5})
        self.assertEqual(len(out),1);self.assertEqual(out[0]['task_kind'],'hospital');self.assertEqual(audit[0]['status'],'assessment')
        self.assertEqual(audit[1]['status'],'target_unresolved');self.assertEqual(audit[2]['status'],'target_unresolved')
    def test_critical_before_regional_when_capacity_limited(self):
        pts=validate_points([{'lat':28.01,'lon':-82.,'priority':'red'},{'lat':28.02,'lon':-82.,'priority':'red'}]);pts[0]['task_kind']='regional overview';pts[1]['task_kind']='hospital'
        r=distributed_plan(pts,[{'id':'A','lat':28.,'lon':-82.}],1,0,True,1,profiles=PROFILES)
        self.assertEqual(r['selected']['assignments'][0]['point'],'P02');self.assertEqual(OLD['jetson']['endurance'],20)
    def test_replay_backend_and_pdf(self):
        b={**self.body,'avoid_red':False,'home':{'name':'Synthetic red home','type':'other','lat':26.45,'lon':-82.11}}
        lead={'name':'Synthetic test hospital','type':'hospital','locality':'Lee','note':'Test only','address':'test','address_sources':[{'url':'https://example.com'}]}
        evidence={'mode':'live_grounded','model':'gemini-test','sites':[],'suggestions':[lead],'sources':[],'queries':[],'usage':{}}
        with patch('app.research',return_value=evidence),patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'Synthetic test match'}):
            r=self.w.plan({**b,'mode':'live'})
        self.assertEqual(r['concern_policy']['method'],'county_replay');self.assertTrue(r['home_comparison']['excluded']);self.assertEqual(r['critical_summary']['hospital']['total'],1)
        self.assertEqual(r['plan']['profiles'],PROFILES);self.assertTrue(all(s['id'] not in ('BAD','HOME') for s in r['research']['sites']))
        self.assertTrue(build_pdf(r,self.w.counties).startswith(b'%PDF'))
    def test_live_critical_separation_and_no_extra_provider_when_cached(self):
        lead={'name':'Synthetic test hospital','type':'hospital','locality':'Lee','note':'Test only','address':'test','address_sources':[{'url':'https://example.com'}]}
        evidence={'mode':'live_grounded','model':'gemini-test','sites':[],'suggestions':[lead],'sources':[],'queries':[],'usage':{}}
        with patch('app.research',return_value=evidence) as provider,patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'Synthetic test match'}):
            r=self.w.plan({**self.body,'mode':'live'});self.assertEqual(r['critical_summary']['hospital']['total'],1)
            self.assertNotIn('Synthetic test hospital',[x['name'] for x in r['research']['sites']]);self.assertEqual(r['research']['suggestions'][0]['status'],'assessment')
            self.w.plan({**self.body,'mode':'live'});self.assertEqual(provider.call_count,1)
    def test_normal_planner_retains_profiles(self):
        r=self.w.plan({**self.body,'study_region':None,'points':[{'lat':26.45,'lon':-82.11,'priority':'red'}]})
        self.assertEqual(r['plan']['profiles'],OLD);self.assertIsNone(r['storm_replay'])

if __name__=='__main__':unittest.main()
