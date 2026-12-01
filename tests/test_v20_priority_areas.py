import unittest
from app import Workspace
from case_study import MILTON
from priority_areas import buffer_ring, containing_polygon, RADIUS_KM
from model import distance

class PriorityAreaTests(unittest.TestCase):
    def test_radius_and_closure(self):
        p=MILTON['points'][0];ring=buffer_ring(p)
        self.assertEqual(ring[0],ring[-1]);self.assertEqual(len(ring),49)
        for lon,lat in ring:
            self.assertAlmostEqual(distance(p,{"lat":lat,"lon":lon}),RADIUS_KM,places=3)
    def test_coastal_polygon_and_no_new_tasks(self):
        w=Workspace();self.assertTrue(all(containing_polygon(p,w.counties) for p in MILTON['points']))
        b={'mode':'catalog','study_region':'milton_lee','points':MILTON['points'],'jetson':2,'uas':3,'rounds':2,'suitable':True,'require_all':True}
        r=w.plan(b);self.assertEqual(len(r['points']),7);self.assertEqual(r['plan']['total_weight'],27)
        self.assertFalse(r['priority_context']['affects_optimizer']);self.assertEqual(w.info()['priority_context']['radius_km'],2)
        self.assertEqual(len(r['points']),len(MILTON['points']))
