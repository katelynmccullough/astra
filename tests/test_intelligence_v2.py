import json
import pytest
from engine.intelligence import digest, save_result, ExtractionError
from engine.intelligence_v2 import REPORT_IDS, validate_groups, extract_live_v2, load_cached_v2


def fixture():
    text = 'Example Lake experienced flooding.'
    reports = [dict(id=r, title='Example', date='2024-10-10', url='https://example.invalid', text=text, sha256=digest(text)) for r in REPORT_IDS]
    item = dict(location='Example Lake', hazard='flooding', observation='Flooding reported.', evidence=text, assessment='Review historical flooding.')
    groups = {r: {'findings': [], 'note': 'No other qualifying observations.'} for r in REPORT_IDS}
    groups['MIL-01']['findings'] = [item]
    groups['MIL-02']['findings'] = [item]
    return reports, groups


class Response:
    def __init__(self, groups, code=200): self.groups, self.status_code = groups, code
    def json(self): return {'candidates': [{'finishReason':'STOP', 'content':{'parts':[{'text':json.dumps(self.groups)}]}}], 'usageMetadata':{'promptTokenCount':123}}


def test_each_report_accounted_for_and_ids_unique():
    reports, groups = fixture()
    valid, rejected, audit = validate_groups(groups, reports)
    assert len(valid) == 2 and not rejected and len(audit) == 5
    assert len({x['id'] for x in valid}) == 2
    del groups['MIL-05']
    with pytest.raises(ValueError): validate_groups(groups, reports)


def test_invalid_evidence_rejected():
    reports, groups = fixture()
    groups['MIL-02']['findings'][0] = {**groups['MIL-02']['findings'][0], 'evidence':'Invented.'}
    valid, rejected, audit = validate_groups(groups, reports)
    assert len(valid) == len(rejected) == 1 and audit[1]['rejected'] == 1


def test_one_request_and_snapshot_cache(tmp_path):
    reports, groups = fixture(); calls = []
    def post(*a, **kw):
        calls.append(kw); return Response(groups)
    result = extract_live_v2(reports, 'test-key', post=post)
    assert len(calls) == 1 and calls[0]['json']['generationConfig']['maxOutputTokens'] == 8192
    assert result['usage']['promptTokenCount'] == 123
    p = tmp_path/'cache.json'; save_result(p, result)
    assert load_cached_v2(p, reports)['mode'] == 'cached_gemini'
    reports[0]['sha256'] = 'changed'
    with pytest.raises(ValueError): load_cached_v2(p, reports)


def test_overload_never_retries():
    reports, groups = fixture(); calls=[]
    def post(*a, **kw): calls.append(1); return Response(groups, 503)
    with pytest.raises(ExtractionError, match='503'): extract_live_v2(reports, 'test-key', post=post)
    assert len(calls) == 1
