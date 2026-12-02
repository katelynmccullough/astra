"""Final v4 regression fixtures. No live network or credentials."""
import io,json,unittest,urllib.error
from unittest.mock import patch
from app import Workspace
from fleet_v4 import distributed
from aircraft_library import PROFILES
from research import research,parse_result
from plan_pdf import build_pdf
from test_v33_research import response

def counts(**kw):return {k:kw.get(k,0) for k in PROFILES}

class V4Tests(unittest.TestCase):
    def setUp(self):self.w=Workspace()
    def test_airplane_requires_airport(self):
        p=[{'id':'P01','lat':28.,'lon':-82.,'weight':5}];a={'id':'A','lat':28.,'lon':-82.,'type':'warehouse'};b={**a,'id':'B','type':'airport'}
        self.assertEqual(distributed(p,[a],counts(plane=1))['selected']['assignments'],[]);self.assertEqual(distributed(p,[a,b],counts(plane=1))['selected']['assignments'][0]['base'],'B')
    def test_five_type_caps_rounds_and_limit(self):
        p=[{'id':f'P{i:02}','lat':28.+i*.001,'lon':-82.,'weight':5} for i in range(10)];s=[{'id':'A','lat':28.,'lon':-82.,'type':'airport'},{'id':'B','lat':28.01,'lon':-82.,'type':'airport'}];cap={k:1 for k in PROFILES};r=distributed(p,s,cap,2,True,1);self.assertTrue(r['full_coverage_met']);self.assertEqual(len(r['selected']['assignments']),10);self.assertEqual(len({d['base'] for d in r['selected']['deployments']}),1);self.assertTrue(all(sum(d['count'] for d in r['selected']['deployments'] if d['aircraft']==k)<=1 for k in cap))
    def body(self):return {'mode':'live','study_region':'milton_replay','points':[],'jetson':1,'uas':1,'fleet_counts':counts(helicopter=1,plane=1,uas=1),'suitable':True,'rounds':2,'max_sites':2}
    def test_no_inventory_fallback(self):
        self.w.public_data={'bridges':{'records':[{'label':'Old inventory'}]}}
        with patch('app.research',side_effect=ValueError('HTTP 429')) as m:
            with self.assertRaisesRegex(ValueError,'429'):self.w.plan(self.body())
        self.assertEqual(m.call_count,1);self.assertFalse(self.w.exports);self.assertNotIn('public_data',self.w.info());self.assertNotIn('hazard_layers',self.w.info())
    def test_focused_prompt_and_alternate_model(self):
        p=[{'area':'Lee County','priority':'red','study_region':'milton_replay'}];calls=[]
        fixtures=[response([],grounded=False),response(['LEAD | Fixture hospital | hospital | Lee | Public health | 10 Example St, City, FL 12345'])]
        def opener(req,timeout):
            calls.append((req.full_url,json.loads(req.data)['contents'][0]['parts'][0]['text']));return io.BytesIO(json.dumps(fixtures.pop(0)).encode())
        with patch.dict('os.environ',{'ASTRA_REGIONAL_MODEL':''}):r=research(p,[],key='fixture',opener=opener,focused=True)
        self.assertEqual(len(calls),2);self.assertIn('gemini-3.5-flash:',calls[0][0]);self.assertIn('gemini-3.5-flash-lite:',calls[1][0]);self.assertIn('not local canal crossings',calls[0][1]);self.assertTrue(r['sources']);self.assertEqual(r['request_count'],2)
    def test_focused_quota_no_retry(self):
        p=[{'area':'Lee County','priority':'red','study_region':'milton_replay'}];calls=[]
        def opener(req,timeout):calls.append(req);raise urllib.error.HTTPError(req.full_url,429,'quota',{},io.BytesIO(b'{}'))
        with self.assertRaisesRegex(ValueError,'429'):research(p,[],key='fixture',opener=opener,focused=True)
        self.assertEqual(len(calls),1)
    def test_source_linked_bridge_address(self):
        line='LEAD | Fixture Causeway | bridge | Lee | Public crossing | 10 Example St, City, FL 12345'
        r=parse_result(response([line]),[]);self.assertEqual(r['suggestions'][0]['address'],'10 Example St, City, FL 12345')
        bad=response([line]);bad['candidates'][0]['groundingMetadata']['groundingSupports']=[];self.assertNotIn('address',parse_result(bad,[])['suggestions'][0])
    def test_mixed_targets_saved_fallback_and_pdf(self):
        def lead(name,kind,addr):return {'name':name,'type':kind,'locality':'Lee','note':'Synthetic fixture','address':addr,'address_sources':[{'url':'https://example.org'}]}
        leads=[lead('Fixture hospital','hospital','h'),lead('Fixture Causeway','bridge','b'),lead('Fixture emergency center','critical service','e')]
        ev={'mode':'live_grounded','model':'gemini-test','provider':'test','request_count':4,'sites':[],'suggestions':leads,'sources':[{'url':'https://example.org','title':'Fixture'}],'queries':[],'usage':{}}
        coords={'h':{'lat':26.45,'lon':-82.11},'b':{'lat':26.46,'lon':-82.10},'e':{'lat':26.59,'lon':-81.86}}
        with patch('app.research',return_value=ev),patch('app.geocode',side_effect=coords.get):r=self.w.plan(self.body())
        self.assertEqual({p['task_kind'] for p in r['points']},{'hospital','bridge','critical service'});self.assertNotIn('public_data',r);self.assertTrue(build_pdf(r,self.w.counties).startswith(b'%PDF'))
        with patch('app.research',side_effect=ValueError('HTTP 429')) as m:r2=self.w.plan({**self.body(),'refresh_research':True})
        self.assertEqual(m.call_count,1);self.assertEqual(r2['research']['mode'],'cached_grounded');self.assertEqual(r['points'],r2['points'])
