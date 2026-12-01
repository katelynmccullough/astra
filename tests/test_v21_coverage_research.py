import unittest, io, json
from unittest.mock import patch
from app import Workspace
from case_study import MILTON
from research import research, MissingGrounding
from coverage_research import merge, public_region

class CoverageResearchTests(unittest.TestCase):
    def setup_fixture(self):
        w=Workspace();points=MILTON['points'];base={'mode':'live','points':points,'study_region':'milton_lee','jetson':2,'uas':3,'rounds':2,'suitable':True}
        def lead(i):
            return {'name':f'Synthetic facility {i}','type':'other','locality':'Lee County','note':'Mocked fixture only','address':f'{100+i} Example Road, Florida, FL 33957','address_sources':[{'url':f'https://example.org/{i}','title':f'Fixture {i}'}]}
        def result(catalog,inds,model):
            return {'mode':'live_grounded','model':model,'provider':'google_cloud','sites':catalog[:1],'suggestions':[lead(i) for i in inds], 'sources':[{'url':f'https://example.org/{i}','title':f'Fixture {i}'} for i in inds],'request_count':1,'usage_attempts':[{'totalTokenCount':100}]}
        def locate(address):
            p=points[int(address.split()[0])-100];return {'lat':p['lat'],'lon':p['lon'],'matched_address':address}
        return w,base,result,locate
    def test_gap_research_additive_and_bounded(self):
        w,b,result,locate=self.setup_fixture();calls=[]
        def fake(points,catalog,grounded=True,**kw):
            calls.append((points,kw))
            if kw.get('gap_focus'):
                self.assertNotIn('Eastern Sanibel area',[p['research_region'] for p in points]);return result(catalog,[0,3,5,6],'gemini-backup-test')
            return result(catalog,[2],'gemini-initial-test')
        with patch('app.research',side_effect=fake),patch('app.geocode',side_effect=locate):
            out=w.plan(b); again=w.plan(b)
        self.assertEqual(len(calls),2);self.assertEqual(out['research']['request_count'],2)
        g=out['research']['gap_research'];self.assertGreater(g['initial_unreachable_weight'],g['final_unreachable_weight']);self.assertEqual(g['final_unreachable_weight'],0)
        self.assertEqual(out['plan']['selected']['reduced_weight'],27);self.assertEqual(len(out['points']),7);self.assertEqual(out['plan']['total_weight'],27)
        self.assertEqual(out['research']['auto_candidate_count'],5);self.assertEqual(again['plan']['selected']['reduced_weight'],27);self.assertEqual(again['research']['mode'],'cached_grounded')
        self.assertIn('Synthetic facility 2',[s['name'] for s in out['research']['sites']])
        self.assertEqual(out['plan']['radii'],{'jetson':4.0,'uas':6.5})
        from plan_pdf import build_pdf
        pdf=build_pdf(out,w.counties);self.assertTrue(pdf.startswith(b'%PDF'))
    def test_secondary_failure_retains_original_and_does_not_retry(self):
        w,b,result,locate=self.setup_fixture()
        def fake(points,catalog,grounded=True,**kw):
            if kw.get('gap_focus'):raise ValueError('HTTP 429')
            return result(catalog,[2],'gemini-initial-test')
        with patch('app.research',side_effect=fake) as mock,patch('app.geocode',side_effect=locate):out=w.plan(b)
        self.assertEqual(mock.call_count,2);self.assertEqual(out['research']['gap_research']['status'],'unavailable');self.assertEqual(out['research']['auto_candidate_count'],1)
        self.assertEqual(out['plan']['selected']['reduced_weight'],8)
    def test_gap_prompt_has_broad_labels_not_coordinates_and_one_request(self):
        requests=[]
        def opener(req,timeout):
            requests.append(json.loads(req.data));return io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'uncited'}]}}]}).encode())
        with self.assertRaises(MissingGrounding):research([{'area':'Lee County','priority':'red','lat':26.455,'lon':-82.145,'research_region':'Western Sanibel area'}],[],key='mock',opener=opener,gap_focus=True)
        self.assertEqual(len(requests),1);prompt=requests[0]['contents'][0]['parts'][0]['text'];self.assertIn('Western Sanibel area',prompt);self.assertNotIn('26.455',prompt);self.assertNotIn('-82.145',prompt)
    def test_merge_resolves_duplicate_without_discarding_first(self):
        a={'sites':[],'suggestions':[{'name':'A'}],'sources':[]};b={'sites':[],'suggestions':[{'name':'A','address_sources':[{'url':'https://example.org'}]},{'name':'B'}],'sources':[]}
        out=merge(a,b);self.assertEqual([x['name'] for x in out['suggestions']],['A','B']);self.assertTrue(out['suggestions'][0]['address_sources'])
    def test_region_labels_are_not_exact_coordinates(self):
        w=Workspace();p={'area':'Broward County','lat':26.2,'lon':-80.75};self.assertEqual(public_region(p,w.counties),'western Broward County')
