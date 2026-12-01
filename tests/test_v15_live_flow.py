import io, json, unittest
from unittest.mock import patch
from app import Workspace
from research import research

class LiveFlowTests(unittest.TestCase):
    def test_two_uncited_searches_then_live_catalog(self):
        w=Workspace();a=w.airports[0]; calls=[]
        def opener(req,timeout):
            calls.append((req.full_url,json.loads(req.data)))
            payload={'candidates':[{'content':{'parts':[{'text':'Uncited response'}]},'finishReason':'STOP'}],'usageMetadata':{'totalTokenCount':10}}
            if len(calls)==3:
                prompt=calls[-1][1]['contents'][0]['parts'][0]['text'];catalog=json.loads(prompt.split('\nCatalog: ')[1]);selected=catalog[0]['id']
                payload['candidates'][0]['content']['parts'][0]['text']=json.dumps({'sites':[{'id':selected,'note':'Reference from supplied catalog; all other details unknown'}]})
            return io.BytesIO(json.dumps(payload).encode())
        def live(points,catalog,grounded=True):return research(points,catalog,opener=opener,grounded=grounded)
        with patch('research.cloud_project',return_value='test-project-123'),patch('research.cloud_token',return_value='mock'),patch('app.research',side_effect=live):
            r=w.plan({'mode':'live','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True})
        self.assertEqual(len(calls),3)
        self.assertIn('gemini-3.5-flash-lite:',calls[0][0]);self.assertIn('gemini-3.5-flash:',calls[1][0]);self.assertNotIn('tools',calls[2][1]);self.assertEqual(r['research']['mode'],'live_catalog_ai');self.assertTrue(r['research']['web_research_unavailable']);self.assertEqual(r['research']['request_count'],3);self.assertEqual(len(r['research']['diagnostics']),3);self.assertEqual(r['plan']['evaluated'],1);self.assertEqual(len(r['research']['sites']),1);self.assertFalse(r['research']['sources']);self.assertFalse(r['research']['suggestions'])
