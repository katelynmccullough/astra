import json
import pytest
import requests
from engine.intelligence import (digest, load_reports, validate_findings, extract_live, save_result, load_cached, ExtractionError)


def reports():
    return [dict(id=f'MIL-{i:02d}', date=f'2024-10-{i+9:02d}', title='Test report', url='https://example.invalid/report', text='Example Lake experienced flooding. Other text.', text_type='source_article_text', sha256=digest('Example Lake experienced flooding. Other text.')) for i in range(1,6)]


def finding(**kwargs):
    return dict(source_id='MIL-01', location='Example Lake', hazard='flooding', observation='Flooding was reported.', evidence='Example Lake experienced flooding.', assessment='Review historical surface inundation.', **{}) | kwargs


class Response:
    def __init__(self, status): self.status_code = status
    def json(self):
        return {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': json.dumps({'findings':[finding()]})}]}}]}


def test_report_integrity(tmp_path):
    p = tmp_path/'reports.json'
    rows = reports(); p.write_text(json.dumps(rows)); assert len(load_reports(p)) == 5
    rows[0]['text'] += 'changed'; p.write_text(json.dumps(rows))
    with pytest.raises(ValueError): load_reports(p)


def test_evidence_and_source_validation():
    raw = {'findings':[finding(), finding(evidence='Invented evidence'), finding(source_id='MIL-99'), finding(location='Invented location'), finding()]}
    valid, rejected = validate_findings(raw, reports())
    assert len(valid) == 1 and len(rejected) == 4
    assert valid[0]['review_status'] == 'pending_human_review'


def test_retry_and_fallback():
    calls = []; statuses = iter([503, 503, 200])
    def post(url, **kwargs):
        calls.append(url); assert kwargs['headers']['x-goog-api-key'] == 'fake-key'; return Response(next(statuses))
    result = extract_live(reports(), 'fake-key', ('gemini-test-a','gemini-test-b'), post=post, sleep=lambda _: None)
    assert len(calls) == 3 and result['model'] == 'gemini-test-b' and len(result['findings']) == 1


def test_quota_stops_without_retry():
    calls = []
    def post(*args, **kwargs): calls.append(1); return Response(429)
    with pytest.raises(ExtractionError, match='429'): extract_live(reports(),'fake-key',post=post,sleep=lambda _:None)
    assert len(calls) == 1


def test_cache_is_explicit_and_snapshot_bound(tmp_path):
    rows = reports(); p = tmp_path/'cache.json'
    result = extract_live(rows,'fake-key',post=lambda *a,**k:Response(200))
    save_result(p,result); assert load_cached(p,rows)['mode'] == 'cached_gemini'
    rows[0]['sha256'] = 'changed'
    with pytest.raises(ValueError): load_cached(p,rows)
