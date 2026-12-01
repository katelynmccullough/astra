import io,json,unittest,urllib.error
from research import research,quota_message
class Modes(unittest.TestCase):
    def setUp(self):
        self.catalog=[{'id':'X','name':'Example','city':'Florida','lat':28,'lon':-82}]
        self.points=[{'area':'Polk County','priority':'red'}]
    def test_live_catalog_has_no_search_and_is_labeled(self):
        response={'candidates':[{'content':{'parts':[{'text':'{"sites":[{"id":"X","note":"Catalog only; unknown suitability"}]}'}]}}]}
        def opener(req,timeout):
            self.assertNotIn('tools',json.loads(req.data));return io.BytesIO(json.dumps(response).encode())
        out=research(self.points,self.catalog,key='mock',opener=opener,grounded=False)
        self.assertEqual(out['mode'],'live_catalog_ai');self.assertEqual(out['sources'],[])
    def test_429_no_retry_and_quota_detail(self):
        calls=[]
        def opener(req,timeout):
            calls.append(req);raise urllib.error.HTTPError(req.full_url,429,'quota',{},io.BytesIO(b'{"error":{"details":[{"violations":[{"quotaId":"SearchGroundingRequests"}]}]}}'))
        with self.assertRaisesRegex(ValueError,'SearchGroundingRequests'):
            research(self.points,self.catalog,key='mock',opener=opener)
        self.assertEqual(len(calls),1)
