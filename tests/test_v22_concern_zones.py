import unittest
from app import Workspace
from concern_zones import build_zones, screen, reason, hull
from model import distance
from case_study import MILTON

class ConcernTests(unittest.TestCase):
    def test_red_buffer_and_yellow_not_excluded(self):
        w=Workspace(); p=[{'id':'P01','lat':28.04,'lon':-81.95,'priority':'red'},{'id':'P02','lat':28.11,'lon':-81.90,'priority':'yellow'}]
        zones=build_zones(p,w.counties)
        good,bad=screen([{'id':'a','lat':28.04,'lon':-81.95},{'id':'b','lat':28.11,'lon':-81.90}],zones,w.counties,True)
        self.assertEqual([x['id'] for x in good],['b']); self.assertEqual([x['id'] for x in bad],['a'])
    def test_connected_red_cluster_envelope(self):
        w=Workspace();p=[{'id':str(i),'lat':lat,'lon':lon,'priority':'red'} for i,(lat,lon) in enumerate([(28.04,-81.95),(28.04,-81.91),(28.07,-81.93)])]
        z=build_zones(p,w.counties);self.assertEqual(len(z),1);self.assertEqual(len(z[0]['hull']),4)
        q={'lat':28.0505,'lon':-81.93};self.assertTrue(all(distance(x,q)>2 for x in p));self.assertIn('cluster envelope',reason(q,z,w.counties))
        p.append({'id':'far','lat':28.15,'lon':-81.85,'priority':'red'});self.assertEqual(len(build_zones(p,w.counties)),2)
    def test_exclusion_reaches_solver_and_all_excluded(self):
        w=Workspace();p=MILTON['points'][0]; home={'lat':p['lat'],'lon':p['lon'],'name':'Synthetic base','type':'other'}
        body={'mode':'catalog','points':[p],'jetson':2,'uas':3,'rounds':2,'suitable':True,'home':home,'only_reviewed':True,'avoid_red':True,'require_all':True}
        out=w.plan(body);self.assertEqual(out['plan']['selected']['assignments'],[]);self.assertEqual(len(out['research']['sites']),0);self.assertEqual(out['research']['excluded_sites'][0]['id'],'HOME');self.assertTrue(out['home_comparison']['excluded']);self.assertFalse(out['plan']['full_coverage_met']);self.assertEqual(len(out['points']),1)
        from plan_pdf import build_pdf
        self.assertTrue(build_pdf(out,w.counties).startswith(b'%PDF'))
        body['avoid_red']=False;out=w.plan(body);self.assertEqual(len(out['plan']['selected']['assignments']),1)
    def test_supplemental_screening_preserves_unreachable_diagnosis(self):
        from unittest.mock import patch
        from test_v21_coverage_research import CoverageResearchTests
        w,b,result,locate=CoverageResearchTests().setup_fixture();b['avoid_red']=True
        def fake(points,catalog,grounded=True,**kw):return result(catalog,[0,3,5,6] if kw.get('gap_focus') else [2],'gemini-test')
        with patch('app.research',side_effect=fake),patch('app.geocode',side_effect=locate):out=w.plan(b)
        excluded={s['id'] for s in out['research']['excluded_sites']};self.assertTrue(excluded);self.assertTrue(all(x['base'] not in excluded for x in out['plan']['selected']['assignments']));self.assertEqual(len(out['points']),7)
        self.assertTrue(all(s['id'] not in excluded for s in out['research']['sites']))
if __name__=='__main__':unittest.main()
