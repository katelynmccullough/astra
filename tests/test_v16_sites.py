import unittest
from unittest.mock import patch
from app import Workspace
from model import optimize

class SiteAuditTests(unittest.TestCase):
    def test_grounded_research_never_drops_local_or_manual_sites(self):
        w=Workspace(); a=w.airports[0]; calls=[]
        def fake(points,catalog,grounded=True):
            calls.append(catalog)
            return {'mode':'live_grounded','model':'gemini-test','sites':[catalog[-1]],'suggestions':[{'name':'Synthetic campus','type':'other','locality':'Florida','note':'Public identity only'}],'sources':[{'title':'Fixture','url':'https://example.org'}]}
        body={'mode':'live','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True,'facilities':[{'name':'Synthetic campus','type':'other','lat':a['lat'],'lon':a['lon']}]}
        with patch('app.research',side_effect=fake):
            r=w.plan(body); limited=w.plan({**body,'only_reviewed':True})
        ids=[x['id'] for x in r['research']['sites']]; self.assertEqual(len(ids),len(calls[0])+1); self.assertIn('USER01',ids)
        self.assertEqual({x['id'] for x in r['plan']['site_audit']},set(ids)); self.assertEqual(len(calls),1)
        self.assertEqual(r['research']['sites'][-1]['candidate_basis'],'Gemini lead / user-marked location')
        self.assertEqual([x['id'] for x in limited['research']['sites']],['USER01']);self.assertEqual(limited['plan']['evaluated'],1)
        self.assertEqual(limited['plan']['selected']['assignments'][0]['base'],'USER01')
        self.assertTrue(limited['research']['only_reviewed'])
    def test_manual_site_audit_for_unselected_and_unreachable_sites(self):
        points=[{'id':'P01','lat':28.,'lon':-82.,'weight':5}]
        sites=[{'id':'A','lat':28.,'lon':-82.},{'id':'B','lat':28.,'lon':-82.5}]
        result=optimize(points,sites,1,1,True); audit={x['id']:x for x in result['site_audit']}
        self.assertEqual(audit['B']['pairs_evaluated'],3); self.assertEqual(audit['B']['solo_count'],0);self.assertIsNone(audit['B']['best_used_weight']);self.assertEqual(audit['A']['selected_count'],1)
        self.assertEqual(optimize(points,sites,0,1,True)['site_audit'][1]['pairs_evaluated'],1)
    def test_only_reviewed_requires_site(self):
        w=Workspace();a=w.airports[0]
        with self.assertRaisesRegex(ValueError,'Add a home base'):
            w.plan({'mode':'live','points':[{'lat':a['lat'],'lon':a['lon'],'priority':'red'}],'jetson':1,'uas':1,'suitable':True,'only_reviewed':True})
