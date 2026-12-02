import unittest
from unittest.mock import patch
from app import Workspace
from storm_replay import screen, critical_targets
from bridge_inventory import parse_inventory
from research import parse_result

class InfrastructureTests(unittest.TestCase):
    def setUp(self):
        self.w=Workspace()
        self.w.airports=[{'id':'Y','name':'Synthetic yellow logistics reference','city':'Collier','lat':26.1526,'lon':-81.7753}, {'id':'R','name':'Synthetic red reference','city':'Lee','lat':26.45,'lon':-82.11}, {'id':'G','name':'Synthetic green reference','city':'Broward','lat':26.073,'lon':-80.153}]
        self.body={'mode':'live','study_region':'milton_replay','points':[],'jetson':2,'uas':2,'rounds':2,'suitable':True,'max_sites':2}
        self.hospital={'name':'Synthetic hospital','type':'hospital','locality':'Lee','note':'Test only','address':'example','address_sources':[{'url':'https://example.com'}]}
        self.bridge={'name':'Synthetic road bridge','type':'bridge','locality':'Lee','note':'Test only','bridge_id':'123456','address_sources':[{'url':'https://example.com'}]}
    def response(self, leads):
        return {'mode':'live_grounded','model':'gemini-test','provider':'test','request_count':1,'sites':[],'suggestions':leads,'sources':[],'queries':[],'usage':{}}
    def test_yellow_allowed_red_excluded(self):
        eligible,excluded=screen(self.w.airports,self.w.counties)
        self.assertEqual({p['id'] for p in eligible},{'G','Y'})
        self.assertEqual(next(p['zone_tier'] for p in eligible if p['id']=='Y'),'yellow')
        self.assertEqual([p['id'] for p in excluded],['R'])
    def test_two_research_passes_named_targets_and_cached(self):
        self.assertEqual(self.w.info()['storm_replay']['points'],[])
        with patch('app.research',side_effect=[self.response([self.hospital]),self.response([self.bridge])]) as ai,patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'Synthetic match'}),patch.object(self.w.bridge_inventory,'lookup',return_value={'lat':26.46,'lon':-82.10}):
            result=self.w.plan(self.body); again=self.w.plan(self.body)
            self.assertEqual(ai.call_count,2)
            self.assertTrue(ai.call_args_list[1].kwargs['gap_focus'])
            self.assertEqual(result['research']['request_count'],2)
            self.assertEqual({p['task_kind'] for p in result['points']},{'hospital','bridge'})
            self.assertEqual(result['plan']['point_count'],2)
            self.assertEqual(len(result['plan']['selected']['assignments']),2)
            self.assertEqual(again['points'],result['points'])
            self.assertNotIn('R',{s['id'] for s in result['research']['sites']})
            self.assertTrue(all(s['id'] in ('Y','G') for s in result['research']['sites']))
            from plan_pdf import build_pdf
            self.assertTrue(build_pdf(result,self.w.counties).startswith(b'%PDF'))
    def test_no_named_reference_means_no_plan(self):
        with patch('app.research',return_value=self.response([])),self.assertRaisesRegex(ValueError,'No named critical-service'):
            self.w.plan(self.body)
        with self.assertRaisesRegex(ValueError,'requires grounded'):
            self.w.plan({**self.body,'mode':'catalog'})
    def test_bridge_inventory_fixed_width_and_fail_closed(self):
        line=list(' '*445);line[:3]='120';line[3:18]=list('123456'.ljust(15));line[129:137]=list('26270000');line[137:146]=list('082060000')
        r=parse_inventory(''.join(line));self.assertAlmostEqual(r['123456']['lat'],26.45);self.assertAlmostEqual(r['123456']['lon'],-82.1)
        out,audit=critical_targets([self.bridge],[],self.w.counties,lambda _:None,r.get);self.assertEqual(out[0]['task_kind'],'bridge')
        out,audit=critical_targets([{**self.bridge,'address_sources':[]}],[],self.w.counties,lambda _:None,r.get);self.assertFalse(out)
        self.assertEqual(audit[0]['status'],'target_unresolved')
    def test_bridge_id_must_be_source_supported(self):
        line='LEAD | Synthetic bridge | bridge | Lee | Public road crossing | NBI: 123456'
        payload={'candidates':[{'content':{'parts':[{'text':line}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.com','title':'Test'}}],'groundingSupports':[{'segment':{'text':line},'groundingChunkIndices':[0]}]}}]}
        r=parse_result(payload,[]);self.assertEqual(r['suggestions'][0]['bridge_id'],'123456')
        payload['candidates'][0]['groundingMetadata']['groundingSupports']=[]
        self.assertNotIn('bridge_id',parse_result(payload,[])['suggestions'][0])
