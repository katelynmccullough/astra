import io,json, tempfile, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch
from app import Workspace
from research import research

class ReliabilityTests(unittest.TestCase):
    def test_model_override_and_no_quota_retry(self):
        points=[{'area':'Lee County','priority':'red','study_region':'milton_replay'}]
        for model in ('gemini-3.5-flash-lite','gemini-3.5-flash'):
            calls=[]
            def opener(req,timeout):
                calls.append(req.full_url)
                raise urllib.error.HTTPError(req.full_url,429,'quota',{},io.BytesIO(b'{}'))
            with patch.dict('os.environ',{'ASTRA_REGIONAL_MODEL':model}):
                with self.assertRaisesRegex(ValueError,'429'):research(points,[],key='fixture',opener=opener)
            self.assertEqual(len(calls),1)
            self.assertIn(model+':generateContent',calls[0])
    def test_cache_survives_restart_and_failed_refresh(self):
        body={'mode':'live','study_region':'county_plan','county_priorities':{'Lee':'red'},'points':[],'jetson':1,'uas':1,'rounds':1,'suitable':True,'max_sites':2}
        lead={'name':'Synthetic hospital','type':'hospital','locality':'Lee','note':'Fixture only','address':'fixture','address_sources':[{'url':'https://example.org'}]}
        ev={'mode':'live_grounded','model':'gemini-test','provider':'test','request_count':1,'sites':[],'suggestions':[lead],'sources':[{'url':'https://example.org','title':'Fixture'}],'queries':[],'usage':{}}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'local_research_cache.json'; w=Workspace(cache_path=path)
            with patch('app.research',return_value=ev),patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'fixture'}):
                first=w.plan(body)
            self.assertTrue(path.exists());self.assertEqual(first['research']['mode'],'live_grounded')
            w=Workspace(cache_path=path)
            with patch('app.research',side_effect=ValueError('HTTP 429')) as provider,patch('app.geocode',side_effect=AssertionError('Unexpected network lookup')):
                cached=w.plan(body);self.assertEqual(provider.call_count,0)
                fallback=w.plan({**body,'refresh_research':True});self.assertEqual(provider.call_count,1)
                self.assertEqual(fallback['research']['mode'],'cached_grounded');self.assertIn('429',fallback['research']['warning'])
            self.assertEqual(first['points'],cached['points']);self.assertEqual(first['points'],fallback['points']);self.assertEqual(cached['research']['current_request_count'],0)
            self.assertEqual(first['research']['research_saved_at'],fallback['research']['research_saved_at'])
            from plan_pdf import build_pdf
            self.assertTrue(build_pdf(fallback,w.counties).startswith(b'%PDF'))
    def test_no_cache_no_plan_on_quota(self):
        w=Workspace();body={'mode':'live','study_region':'county_plan','county_priorities':{'Lee':'red'},'points':[],'jetson':1,'uas':1,'rounds':1,'suitable':True,'max_sites':2}
        with patch('app.research',side_effect=ValueError('HTTP 429')):
            with self.assertRaisesRegex(ValueError,'429'):w.plan(body)
        self.assertFalse(w.exports)
