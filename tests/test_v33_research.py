"""Regional research regression fixtures. No network or Gemini credentials used."""
import io,json,unittest,urllib.error
from unittest.mock import patch
from research import research,parse_result
from coverage_research import merge
from storm_replay import critical_targets
from app import Workspace


def response(lines,*,grounded=True,finish='STOP'):
    meta={'groundingChunks':[{'web':{'uri':'https://example.org/public','title':'Synthetic source'}}],
          'groundingSupports':[{'segment':{'text':line},'groundingChunkIndices':[0]} for line in lines]}
    return {'candidates':[{'content':{'parts':[{'text':'\n'.join(lines)}]},'finishReason':finish,'groundingMetadata':meta if grounded else {}}], 'usageMetadata':{'totalTokenCount':100}}

class V33(unittest.TestCase):
    def setUp(self):
        self.points=[{'area':name+' County','research_region':name+' County','priority':'red' if i<4 else 'yellow','study_region':'county_plan'} for i,name in enumerate(['Broward','Martin','Miami-Dade','Palm Beach','Glades','Hendry','Okeechobee'])]
    def test_separate_batches_and_categories(self):
        calls=[]
        fixtures=[response(['LEAD | Synthetic hospital A | hospital | Test | Public health | 10 Example St, City, FL 12345']),
                  response(['LEAD | Synthetic hospital B | hospital | Test | Public health | 20 Example St, City, FL 12345']),
                  response(['LEAD | Synthetic bridge | bridge | Test | Public crossing | NBI: 123456']),
                  response(['LEAD | Synthetic warehouse | warehouse | Test | Public logistics | 30 Example St, City, FL 12345'])]
        def opener(req,timeout):
            calls.append(json.loads(req.data)['contents'][0]['parts'][0]['text']);return io.BytesIO(json.dumps(fixtures[len(calls)-1]).encode())
        first=research(self.points,[],key='fixture',opener=opener)
        extra=research(self.points,[],key='fixture',opener=opener,gap_focus=True,unrepresented=['Glades County'])
        out=merge(first,extra,limit=48)
        self.assertEqual(len(calls),4);self.assertEqual(out['request_count'],4)
        self.assertTrue(all(any(p['area'] in prompt for prompt in calls[:2]) for p in self.points))
        self.assertIn('Glades County',calls[2]);self.assertIn('NBI:',calls[2]);self.assertIn('Do not search for hospitals or bridges',calls[3])
        self.assertEqual({l['type'] for l in out['suggestions']},{'hospital','bridge','warehouse'})
        self.assertEqual(len(out['suggestions']),4)
    def test_one_missing_grounding_pass_retains_other(self):
        fixtures=[response(['No citations'],grounded=False),response(['LEAD | Synthetic bridge | bridge | Test | Public crossing | NBI: 123456'])]
        def opener(req,timeout):return io.BytesIO(json.dumps(fixtures.pop(0)).encode())
        out=research(self.points,[],key='fixture',opener=opener,gap_focus=True)
        self.assertEqual(out['request_count'],2);self.assertEqual(len(out['suggestions']),1)
        self.assertEqual(out['diagnostics'][0]['status'],'failed');self.assertEqual(out['diagnostics'][1]['status'],'completed');self.assertTrue(out['warning'])
    def test_quota_stops_without_second_batch(self):
        calls=[]
        def opener(req,timeout):
            calls.append(req);raise urllib.error.HTTPError(req.full_url,429,'quota',{},io.BytesIO(b'{}'))
        with self.assertRaisesRegex(ValueError,'429'):
            research(self.points,[],key='fixture',opener=opener)
        self.assertEqual(len(calls),1)
    def test_markdown_record_and_bridge_identifier_citation(self):
        line='| LEAD | Synthetic bridge | Bridge | Test | Public crossing | NBI: 123456 [1] |'
        payload=response([line]);payload['candidates'][0]['groundingMetadata']['groundingSupports'][0]['segment']['text']='Structure 123456'
        out=parse_result(payload,[]);self.assertEqual(out['suggestions'][0]['bridge_id'],'123456')
        payload['candidates'][0]['groundingMetadata']['groundingSupports'][0]['segment']['text']='Structure 91234567'
        self.assertNotIn('bridge_id',parse_result(payload,[])['suggestions'][0])
    def test_resolved_reference_limit_does_not_hide_bridge_or_county(self):
        w=Workspace();leads=[];coords={}
        for i in range(25):
            name=f'Hospital fixture {i}';addr=f'Fixture {i}';leads.append({'name':name,'type':'hospital','locality':'Test','note':'Fixture','address':addr,'address_sources':[{'url':'https://example.org'}]});coords[addr]={'lat':26.59+i*.0012,'lon':-81.86}
        leads.append({'name':'Bridge fixture','type':'bridge','locality':'Test','note':'Fixture','bridge_id':'123456','address_sources':[{'url':'https://example.org'}]})
        out,audit=critical_targets(leads,[],w.counties,coords.get,lambda x:{'lat':26.1526,'lon':-81.7753},priority_for=lambda c:'red')
        self.assertEqual(len(out),24);self.assertEqual(len(audit),26);self.assertIn('bridge',{p['task_kind'] for p in out});self.assertIn('Collier County',{p['area'] for p in out});self.assertEqual(sum(x['status']=='target_unresolved' for x in audit),2)
    def test_refresh_explicit_and_partial_county_audit(self):
        w=Workspace();lead={'name':'Synthetic hospital','type':'hospital','locality':'Lee','note':'Fixture','address':'fixture','address_sources':[{'url':'https://example.org'}]}
        ev={'mode':'live_grounded','model':'gemini-test','provider':'test','request_count':1,'sites':[],'suggestions':[lead],'sources':[],'queries':[],'usage':{}}
        body={'mode':'live','study_region':'county_plan','county_priorities':{'Lee':'red','Collier':'yellow'},'points':[],'jetson':1,'uas':1,'rounds':1,'suitable':True,'max_sites':2}
        with patch('app.research',return_value=ev) as ai,patch('app.geocode',return_value={'lat':26.45,'lon':-82.11,'matched_address':'Fixture'}):
            r=w.plan(body);w.plan(body);self.assertEqual(ai.call_count,2);w.plan({**body,'refresh_research':True});self.assertEqual(ai.call_count,4)
        self.assertEqual(r['county_discovery']['Lee']['categories']['hospital'],1);self.assertEqual(r['county_discovery']['Collier']['references'],0)
        from plan_pdf import build_pdf
        self.assertTrue(build_pdf(r,w.counties).startswith(b'%PDF'))
