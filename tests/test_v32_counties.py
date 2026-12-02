import unittest
from unittest.mock import patch
from app import Workspace
from county_scenario import build, screen
from storm_replay import PROFILES
from fleet import distributed_plan

class CountyTests(unittest.TestCase):
    def setUp(self):
        self.w=Workspace()
        self.w.airports=[{'id':'Y','name':'Synthetic yellow reference','city':'Collier','lat':26.1526,'lon':-81.7753},{'id':'R','name':'Synthetic red reference','city':'Lee','lat':26.45,'lon':-82.11},{'id':'G','name':'Synthetic unclassified reference','city':'Broward','lat':26.073,'lon':-80.153}]
        self.body={'mode':'live','study_region':'county_plan','county_priorities':{'Lee':'red','Collier':'yellow','Broward':'green','Miami-Dade':'red'},'points':[],'jetson':2,'uas':2,'rounds':2,'suitable':True,'max_sites':2}
        self.lead={'name':'Synthetic hospital','type':'hospital','locality':'Lee','note':'Fixture only','address':'example','address_sources':[{'url':'https://example.com'}]}
        self.bridge={'name':'Synthetic bridge','type':'bridge','locality':'Collier','note':'Fixture only','bridge_id':'123456','address_sources':[{'url':'https://example.com'}]}
    def response(self, leads):
        return {'mode':'live_grounded','model':'gemini-test','provider':'test','request_count':1,'sites':[],'suggestions':leads,'sources':[],'queries':[],'usage':{}}
    def test_all_counties_and_invalid_input(self):
        selected={c['name']:'red' for c in self.w.counties};self.assertEqual(len(build(selected,self.w.counties)['research_samples']),67)
        for value in ({},{'Not a county':'red'},{'Lee':'blue'}):
            with self.assertRaises(ValueError):build(value,self.w.counties)
    def test_red_excluded_yellow_and_unclassified_retained(self):
        eligible,excluded=screen(self.w.airports,self.w.counties,{'Lee':'red','Collier':'yellow'})
        self.assertEqual({x['id']:x['zone_tier'] for x in eligible},{'Y':'yellow','G':'unclassified'})
        self.assertEqual([x['id'] for x in excluded],['R'])
    def test_named_points_priority_and_pdf(self):
        with patch('app.research',side_effect=[self.response([self.lead]),self.response([self.bridge])]) as ai,patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'Synthetic match'}),patch.object(self.w.bridge_inventory,'lookup',return_value={'lat':26.1526,'lon':-81.7753}):
            result=self.w.plan(self.body);again=self.w.plan(self.body)
            self.assertEqual(ai.call_count,2)
            self.assertIsNone(result['storm_replay']);self.assertEqual(result['county_scenario']['id'],'county_plan')
            self.assertEqual(result['plan']['profiles'],PROFILES)
            self.assertEqual({p['task_kind']:p['priority'] for p in result['points']},{'hospital':'red','bridge':'yellow'})
            self.assertEqual(result['county_discovery']['Miami-Dade']['references'],0)
            self.assertEqual(result['county_discovery']['Lee']['assigned'],1)
            self.assertNotIn('R',{s['id'] for s in result['research']['sites']})
            self.assertEqual(again['points'],result['points'])
            from plan_pdf import build_pdf
            pdf=build_pdf(result,self.w.counties);self.assertTrue(pdf.startswith(b'%PDF'))
    def test_priority_affects_optimizer(self):
        pts=[{'id':'P01','lat':26.45,'lon':-82.11,'weight':5,'task_kind':'bridge','study_region':'county_plan'},{'id':'P02','lat':26.46,'lon':-82.10,'weight':1,'task_kind':'hospital','study_region':'county_plan'}]
        p=distributed_plan(pts,self.w.airports[:1],1,0,True,profiles=PROFILES)
        self.assertEqual(p['selected']['assignments'][0]['point'],'P01')
    def test_no_references_no_plan(self):
        with patch('app.research',return_value=self.response([])),self.assertRaisesRegex(ValueError,'No named critical-service'):
            self.w.plan(self.body)
