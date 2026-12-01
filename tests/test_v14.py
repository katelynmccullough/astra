import io, json, unittest
from unittest.mock import patch
from app import Workspace
from research import research, MissingGrounding

class V14Tests(unittest.TestCase):
    def test_second_search_only_on_missing_sources(self):
        no={'candidates':[{'content':{'parts':[{'text':'No source'}]}}],'usageMetadata':{'totalTokenCount':7}}
        yes={'candidates':[{'content':{'parts':[{'text':'SITE | X | Public catalog reference\nLEAD | Example warehouse | warehouse | Polk County | Public description; availability unknown'}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.org','title':'Example'}}]}}],'usageMetadata':{'totalTokenCount':15}}
        calls=[]
        def opener(req,timeout):
            calls.append(req);return io.BytesIO(json.dumps(no if len(calls)==1 else yes).encode())
        with patch('research.cloud_project',return_value=''),patch('research.key_from_disk',return_value='test-key'):
            result=research([{'area':'Polk County','priority':'red','study_region':'east_polk'}],[{'id':'X','name':'Example','city':'Florida'}],opener=opener)
        self.assertEqual(len(calls),2);self.assertEqual(result['request_count'],2);self.assertEqual(len(result['suggestions']),1);self.assertEqual(result['usage_attempts'][0]['totalTokenCount'],7)
        self.assertIn('gemini-3.5-flash-lite:',calls[0].full_url);self.assertIn('gemini-3.5-flash:',calls[1].full_url);self.assertEqual(result['model'],'gemini-3.5-flash');self.assertEqual(json.loads(calls[0].data)['generationConfig']['thinkingConfig']['thinkingLevel'],'MEDIUM');self.assertEqual(result['diagnostics'][1]['source_chunks'],1)
        prompt=json.loads(calls[0].data)['contents'][0]['parts'][0]['text'];self.assertIn('Winter Haven',prompt);self.assertNotIn('SunTrax',prompt);self.assertNotIn('Publix',prompt)
    def test_second_missing_stops(self):
        calls=[]
        def opener(req,timeout):
            calls.append(req);return io.BytesIO(b'{"candidates":[{"content":{"parts":[{"text":"No sources"}]}}]}')
        with patch('research.cloud_project',return_value=''),patch('research.key_from_disk',return_value='test-key'):
            with self.assertRaises(MissingGrounding):research([{'area':'Polk County','priority':'red'}],[{'id':'X','name':'Example','city':'Florida'}],opener=opener)
        self.assertEqual(len(calls),2)
    def test_pdf_export_is_bound_to_plan(self):
        from plan_pdf import build_pdf
        w=Workspace();a=w.airports[0];r=w.plan({'mode':'catalog','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True})
        self.assertIs(w.exports[r['export_id']],r);self.assertTrue(build_pdf(r,w.counties).startswith(b'%PDF-'))
