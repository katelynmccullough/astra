import unittest
from unittest.mock import patch
from app import Workspace
from case_study import MILTON
from fleet import distributed_plan
from model import validate_points
from facilities import county_at

class RequiredTests(unittest.TestCase):
    def test_requires_low_priority_too_and_expands_rounds(self):
        points=validate_points([{'lat':28.01+i*.001,'lon':-82.,'priority':p} for i,p in enumerate(('red','green','yellow'))])
        sites=[{'id':'A','lat':28.,'lon':-82.}]
        r=distributed_plan(points,sites,1,0,True,1,require_all=True)
        self.assertTrue(r['full_coverage_met']);self.assertEqual(r['requested_rounds'],1);self.assertEqual(r['rounds'],3)
        self.assertEqual(len(r['selected']['assignments']),3);self.assertEqual(len(r['selected']['nominal_assignments']),3)
        self.assertEqual(r['selected']['deployments'][0]['count'],1)
    def test_no_range_override(self):
        points=validate_points([{'lat':28.01,'lon':-82.,'priority':'green'},{'lat':28.2,'lon':-82.,'priority':'red'}])
        r=distributed_plan(points,[{'id':'A','lat':28.,'lon':-82.}],1,0,True,1,require_all=True)
        self.assertFalse(r['full_coverage_met']);self.assertEqual(r['diagnostics']['out_of_range'],['P02']);self.assertEqual(r['rounds'],1)
    def test_mandatory_capacity_infeasible(self):
        points=validate_points([{'lat':28.01+i*.001,'lon':-82.,'priority':'green'} for i in range(5)])
        r=distributed_plan(points,[{'id':'A','lat':28.,'lon':-82.}],1,0,True,1,require_all=True)
        self.assertFalse(r['full_coverage_met']);self.assertEqual(r['rounds'],4);self.assertEqual(len(r['selected']['assignments']),4)
    def test_case_points_and_export(self):
        w=Workspace();self.assertTrue(all(county_at(p['lat'],p['lon'],w.counties)=='Lee County' for p in MILTON['points']))
        self.assertEqual(w.info()['milton_case']['id'],'milton_lee')
        body={'mode':'catalog','study_region':'milton_lee','points':MILTON['points'],'jetson':2,'uas':3,'rounds':2,'suitable':True,'require_all':True}
        with patch('app.research') as ai:
            r=w.plan(body);ai.assert_not_called()
        self.assertEqual(r['case_study']['id'],'milton_lee');self.assertEqual(len(r['points']),7);self.assertEqual(r['points'][0]['label'],'Western Sanibel area');self.assertEqual(r['resources']['rounds'],r['plan']['rounds'])
        self.assertTrue(r['plan']['require_all']);self.assertNotIn('points',r['case_study'])
        from plan_pdf import build_pdf
        pdf=build_pdf(r,w.counties);self.assertTrue(pdf.startswith(b'%PDF'))
    def test_invalid_requirement(self):
        w=Workspace();b={'mode':'catalog','points':MILTON['points'],'jetson':2,'uas':3,'rounds':2,'suitable':True,'require_all':'true'}
        with self.assertRaises(ValueError):w.plan(b)

if __name__=='__main__':unittest.main()
