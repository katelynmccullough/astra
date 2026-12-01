import unittest, io, json, urllib.error
from unittest.mock import patch
import research

class CloudTests(unittest.TestCase):
    def setUp(self):
        self.points=[{'area':'Polk County','priority':'red'}]
        self.catalog=[{'id':'X','name':'Example','city':'Florida','lat':28,'lon':-82}]
        self.payload={'candidates':[{'content':{'parts':[{'text':'{"sites":[{"id":"X","note":"Public catalog reference"}]}'}]},'groundingMetadata':{'groundingChunks':[{'web':{'uri':'https://example.org','title':'Example'}}]}}]}
    @patch('research.cloud_project',return_value='test-project-123')
    @patch('research.cloud_token',return_value='fake-token')
    def test_grounded_cloud_request(self,token,project):
        def opener(req,timeout):
            self.assertEqual(req.full_url,'https://aiplatform.googleapis.com/v1/projects/test-project-123/locations/global/publishers/google/models/gemini-3.5-flash-lite:generateContent')
            self.assertEqual(req.get_header('Authorization'),'Bearer fake-token')
            self.assertEqual(req.get_header('X-goog-user-project'),'test-project-123')
            self.assertIsNone(req.get_header('X-goog-api-key'))
            self.assertEqual(json.loads(req.data)['tools'],[{'googleSearch':{}}])
            return io.BytesIO(json.dumps(self.payload).encode())
        result=research.research(self.points,self.catalog,opener=opener)
        self.assertEqual(result['provider'],'google_cloud')
        self.assertEqual(result['mode'],'live_grounded')
    @patch('research.cloud_project',return_value='test-project-123')
    @patch('research.cloud_token',return_value='fake-token')
    def test_cloud_429_no_fallback(self,token,project):
        calls=[]
        def opener(req,timeout):
            calls.append(req);raise urllib.error.HTTPError(req.full_url,429,'quota',{},io.BytesIO(b'{}'))
        with self.assertRaisesRegex(ValueError,'Google Cloud Gemini HTTP 429'):
            research.research(self.points,self.catalog,opener=opener)
        self.assertEqual(len(calls),1)
    @patch('research.cloud_project',return_value='test-project-123')
    @patch('research.cloud_token',side_effect=ValueError('Login unavailable'))
    def test_missing_login_does_not_call_model(self,token,project):
        def opener(*args,**kwargs):self.fail('Unexpected model request')
        with self.assertRaisesRegex(ValueError,'Login unavailable'):
            research.research(self.points,self.catalog,opener=opener)
