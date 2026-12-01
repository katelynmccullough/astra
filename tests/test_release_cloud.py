import io, json, os, unittest
from unittest.mock import patch
from cloud_runtime import CallBudget, allowed_origins, valid_host
import research

class ReleaseCloudTests(unittest.TestCase):
    @patch.dict(os.environ, {'K_SERVICE':'astra','ASTRA_PUBLIC_ORIGIN':'https://astra-example.run.app'},clear=True)
    def test_exact_cloud_origin(self):
        self.assertEqual(allowed_origins(8080), ('https://astra-example.run.app',))
        self.assertTrue(valid_host('astra-example.run.app',8080))
        self.assertFalse(valid_host('other.run.app',8080))
        self.assertFalse(valid_host('localhost:8080',8080))
    @patch.dict(os.environ, {'K_SERVICE':'astra'},clear=True)
    def test_missing_origin_fails_closed(self):
        self.assertEqual(allowed_origins(8080), ())
    @patch.dict(os.environ, {},clear=True)
    def test_local_default(self):
        self.assertTrue(valid_host('127.0.0.1:8502',8502))
        self.assertFalse(valid_host('evil.example',8502))
    @patch.dict(os.environ, {'K_SERVICE':'astra','ASTRA_MAX_GEMINI_CALLS':'2'},clear=True)
    def test_provider_call_budget(self):
        budget=CallBudget();budget.reserve();budget.reserve()
        with self.assertRaisesRegex(ValueError,'allowance reached'):budget.reserve()
    @patch.dict(os.environ, {'K_SERVICE':'astra'},clear=True)
    def test_cloud_identity(self):
        with patch('research.urllib.request.urlopen',return_value=io.BytesIO(json.dumps({'access_token':'test-only'}).encode())) as request:
            self.assertEqual(research.cloud_token(),'test-only')
            self.assertEqual(request.call_args.args[0].get_header('Metadata-flavor'),'Google')
    @patch.dict(os.environ, {'K_SERVICE':'astra','ASTRA_MAX_GEMINI_CALLS':'0'},clear=True)
    @patch('research.cloud_project',return_value='test-project-123')
    @patch('research.cloud_token',return_value='mock-only')
    def test_budget_blocks_actual_provider_request(self,*_):
        with self.assertRaisesRegex(ValueError,'allowance reached'):
            research.research([{'area':'Lee County','priority':'red'}],[{'id':'X','name':'Example','city':'Florida'}],opener=lambda *a,**k:self.fail('Unexpected network call'))
