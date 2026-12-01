import io,json,unittest
from unittest.mock import patch
from app import Workspace
from automatic_sites import geocode
from research import parse_result

class AutomaticTests(unittest.TestCase):
    def test_only_source_supported_addresses_survive(self):
        address='100 Example Avenue, Winter Haven, FL 33880'
        text=f'LEAD | Synthetic warehouse | warehouse | Winter Haven | Test fixture | {address}\nLEAD | Other lead | other | Winter Haven | Test | 200 Example Avenue, Winter Haven, FL 33880'
        p={'candidates':[{'content':{'parts':[{'text':text}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.org','title':'Fixture'}}],'groundingSupports':[{'segment':{'text':address},'groundingChunkIndices':[0]}]}}]}
        result=parse_result(p,[]);self.assertEqual(result['suggestions'][0]['address'],address);self.assertNotIn('address',result['suggestions'][1]);self.assertNotIn('lat',result['suggestions'][0])
    def test_unique_florida_match_only(self):
        address='100 Example Avenue, Winter Haven, FL 33880'
        match={'matchedAddress':'100 EXAMPLE AVE, WINTER HAVEN, FL, 33880','addressComponents':{'state':'FL','zip':'33880'},'coordinates':{'x':-81.75,'y':28.05}}
        def op(matches):return lambda req,timeout:io.BytesIO(json.dumps({'result':{'addressMatches':matches}}).encode())
        self.assertEqual(geocode(address,op([match]))['lat'],28.05);self.assertIsNone(geocode(address,op([match,match])));self.assertIsNone(geocode('Not a street address',op([match])))
        self.assertIsNone(geocode(address,op([{**match,'addressComponents':{'state':'GA','zip':'33880'}}])))
    def test_automatic_inclusion_and_cache_and_manual_only(self):
        w=Workspace();p=[{'lat':28.021,'lon':-81.741,'priority':'red'},{'lat':28.103,'lon':-81.806,'priority':'red'},{'lat':28.076,'lon':-81.884,'priority':'yellow'}]
        leads=[{'name':f'Synthetic site {i}','type':'warehouse','locality':'Polk County','note':'Synthetic test only','address':f'{100+i} Example Avenue, Winter Haven, FL 33880','address_sources':[{'url':'https://example.org','title':'Fixture'}]} for i in range(3)]
        leads.append({'name':'Unresolved','type':'other','locality':'Polk County','note':'No address'})
        def fake(points,catalog,grounded=True):return {'mode':'live_grounded','model':'gemini-test','sites':catalog[:1],'suggestions':leads,'sources':[{'url':'https://example.org','title':'Fixture'}]}
        def locate(addr):return {**{k:p[int(addr.split()[0])-100][k] for k in ('lat','lon')},'matched_address':addr}
        b={'mode':'live','points':p,'jetson':1,'uas':2,'rounds':2,'suitable':True,'home':{'name':'Synthetic home','type':'other','lat':28.15,'lon':-81.85}}
        with patch('app.research',side_effect=fake) as ai,patch('app.geocode',side_effect=locate) as geo:
            r=w.plan(b);again=w.plan(b);limited=w.plan({**b,'only_reviewed':True})
        self.assertEqual(r['research']['auto_candidate_count'],3);self.assertEqual(r['plan']['selected']['reduced_weight'],13);self.assertEqual(ai.call_count,1);self.assertEqual(geo.call_count,3)
        self.assertEqual(len(r['research']['suggestions']),4);self.assertEqual(r['research']['suggestions'][-1]['status'],'unresolved');self.assertEqual(again['research']['mode'],'cached_grounded');self.assertEqual([s['id'] for s in limited['research']['sites']],['HOME'])
        self.assertTrue(all(1<=a['round']<=2 for a in r['plan']['selected']['assignments']))
        from plan_pdf import build_pdf
        self.assertTrue(build_pdf(r,w.counties).startswith(b'%PDF'))
    def test_round_slots_unique(self):
        from fleet import solve
        from model import validate_points
        points=validate_points([{'lat':28.01+i*.001,'lon':-82.,'priority':priority} for i,priority in enumerate(('green','red','yellow'))]);r=solve(points,[{'id':'A','lat':28.,'lon':-82.}],1,0,3)
        self.assertEqual([a['point'] for a in r['assignments']],['P02','P03','P01']);self.assertEqual([a['round'] for a in r['assignments']],[1,2,3]);self.assertEqual(len({(a['base'],a['aircraft'],a['round'],a['aircraft_number']) for a in r['assignments']}),3)
if __name__=='__main__':unittest.main()
