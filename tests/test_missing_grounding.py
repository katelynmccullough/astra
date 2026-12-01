import unittest
from unittest.mock import patch
from app import Workspace
from research import MissingGrounding, parse_result

class MissingGroundingTests(unittest.TestCase):
    def test_no_citations_rejects_ai_response(self):
        payload={'candidates':[{'content':{'parts':[{'text':'{"sites":[{"id":"X","note":"Unsupported"}]}'}]}}], 'usageMetadata':{'totalTokenCount':12}}
        with self.assertRaises(MissingGrounding) as ctx:
            parse_result(payload, [], True)
        self.assertEqual(ctx.exception.usage['totalTokenCount'],12)

    def test_live_catalog_fallback_really_changes_candidates(self):
        w=Workspace(); a=w.airports[0]
        body={'mode':'live','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True}
        def fake(points,catalog,grounded=True):
            if grounded:raise MissingGrounding({'attempts':[{'totalTokenCount':12},{'totalTokenCount':13}]})
            return {'mode':'live_catalog_ai','model':'gemini-3.5-flash-lite','sites':[{**catalog[0],'research_note':'Supplied reference only; suitability unknown'}],'sources':[],'suggestions':[],'queries':[],'usage':{'totalTokenCount':14},'request_count':1}
        with patch('app.research',side_effect=fake) as mock:
            result=w.plan(body)
        r=result['research']
        self.assertEqual(mock.call_count,2)
        self.assertEqual(r['mode'],'live_catalog_ai')
        self.assertTrue(r['web_research_unavailable'])
        self.assertEqual(r['request_count'],3)
        self.assertEqual(len(r['sites']),1)
        self.assertEqual(result['plan']['evaluated'],1)
        self.assertEqual(w.cache,{})
        self.assertFalse(r['sources'])
        self.assertFalse(r['suggestions'])

    def test_failed_ai_fallback_does_not_silently_build_offline_plan(self):
        w=Workspace(); a=w.airports[0]
        body={'mode':'live','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True}
        with patch('app.research',side_effect=[MissingGrounding({'attempts':[{},{}]}),ValueError('Model unavailable')]) as mock:
            with self.assertRaisesRegex(ValueError,'Model unavailable'):w.plan(body)
        self.assertEqual(mock.call_count,2)
        self.assertEqual(w.exports,{})
