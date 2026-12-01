import json, unittest, io
from unittest.mock import patch
from app import Workspace
from research import parse_result, research, MissingGrounding

class FacilityTests(unittest.TestCase):
    def setUp(self):
        self.w=Workspace()
        a=self.w.airports[0]
        self.p={'lat':a['lat'],'lon':a['lon'],'priority':'red','area':'Polk County'}
        self.f={'name':'Synthetic warehouse','type':'warehouse','lat':a['lat'],'lon':a['lon']}
        self.home={**self.f,'name':'Synthetic storage','lat':a['lat']+.5}
        self.body={'mode':'catalog','points':[self.p],'jetson':1,'uas':1,'suitable':True,'home':self.home,'facilities':[self.f],'coordination':self.home}
    def test_custom_and_home_baseline(self):
        r=self.w.plan(self.body)
        self.assertEqual(r['home']['id'],'HOME'); self.assertEqual(r['coordination']['id'],'COORD')
        self.assertEqual(r['custom_facilities'][0]['id'],'USER01')
        self.assertEqual(r['home_comparison']['count'],0)
        self.assertEqual(len(r['plan']['selected']['assignments']),1)
        self.assertNotIn('COORD',[s['id'] for s in r['research']['sites']])
        self.assertIn('USER01',[s['id'] for s in r['research']['sites']])
        self.assertGreaterEqual(r['plan']['selected']['reduced_weight'],r['home_comparison']['reduced_weight'])
    def test_invalid_and_duplicate_sites(self):
        with self.assertRaises(ValueError):self.w.plan({**self.body,'facilities':[self.f,self.f]})
        with self.assertRaises(ValueError):self.w.plan({**self.body,'facilities':[{**self.f,'lat':float('nan')}]})
        with self.assertRaises(ValueError):self.w.plan({**self.body,'facilities':[{**self.f,'lat':25,'lon':-87}]})
    def test_suggestions_are_not_coordinates_or_candidates(self):
        a=self.w.airports[0]
        payload={'candidates':[{'content':{'parts':[{'text':json.dumps({'sites':[{'id':a['id'],'note':'Catalog reference'}],'suggestions':[{'name':'Test public works','type':'public works','locality':'Test city','note':'Public description only','lat':28,'lon':-82},{'name':'Invalid type','type':'invented','locality':'Test','note':'Test'}]})}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.org','title':'Example'}}]}}]}
        result=parse_result(payload,[a]);self.assertEqual(len(result['suggestions']),1)
        self.assertNotIn('lat',result['suggestions'][0]);self.assertEqual([s['id'] for s in result['sites']],[a['id']])
        self.assertFalse(parse_result(payload,[a],False)['suggestions'])
    def test_private_inputs_not_sent_and_research_reused(self):
        def fake(points,catalog,grounded=True):
            self.assertNotIn('Synthetic',json.dumps(catalog))
            return {'mode':'live_grounded','sites':catalog,'suggestions':[{'name':'Public lead','type':'warehouse','locality':'Florida','note':'Unverified'}],'sources':[{'url':'https://example.org','title':'Example'}]}
        with patch('app.research',side_effect=fake) as m:
            r=self.w.plan({**self.body,'mode':'live'})
            r2=self.w.plan({**self.body,'mode':'live','facilities':[],'home':None})
        self.assertEqual(m.call_count,1);self.assertEqual(r2['research']['mode'],'cached_grounded')
        self.assertFalse(any(s['id'].startswith('USER') or s['id']=='HOME' for s in r2['research']['sites']))
        self.assertNotIn('Public lead',[s['name'] for s in r['research']['sites']])
