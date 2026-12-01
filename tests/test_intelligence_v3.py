import json
import pytest
from engine.intelligence import digest,save_result,ExtractionError
from engine.intelligence_v3 import candidate_passages,validate_output,extract_live_v3,load_cached_v3


def fixture():
    texts=['Example Road flooded.\n\nOffice hours are normal.','NW and SE areas have tree damage.','Lake A drains into Lake B. Both are at flood level.']
    reports=[dict(id=f'MIL-{i+1:02d}',date='2024-10-10',title='Test',url='https://example.invalid',text=t,sha256=digest(t)) for i,t in enumerate(texts)]
    passages=candidate_passages(reports)
    raw={'passages':[{'passage_id':p['passage_id'],'findings':[]} for p in passages]}
    raw['passages'][0]['findings']=[dict(location='Example Road',hazard='flooding',observation='Flooding reported.')]
    raw['passages'][1]['findings']=[dict(location=l,hazard='tree_damage',observation='Tree damage reported.') for l in ('NW','SE')]
    raw['passages'][2]['findings']=[dict(location=l,hazard='flooding',observation='Flood-level conditions reported.') for l in ('Lake A','Lake B')]
    return reports,raw


def test_evidence_first_and_broad_locations():
    reports,raw=fixture(); checked=validate_output(raw,reports)
    assert checked['candidate_count']==3 and len(checked['findings'])==5
    assert not checked['missing_passages'] and not checked['rejected']
    assert checked['findings'][3]['evidence']==reports[2]['text']
    assert checked['findings'][1]['review_status']=='pending_human_review'


def test_unknown_location_and_unclassified_passage():
    reports,raw=fixture(); raw['passages'][0]['findings'][0]['location']='Invented lake';raw['passages'].pop()
    checked=validate_output(raw,reports)
    assert len(checked['rejected'])==1 and len(checked['missing_passages'])==1
    assert len(checked['findings'])==2


def test_duplicate_passage_group_rejected():
    reports,raw=fixture();raw['passages'].append(raw['passages'][0])
    with pytest.raises(ValueError,match='Duplicate'): validate_output(raw,reports)


def test_single_call_and_cache(tmp_path):
    reports,raw=fixture();calls=[]
    class Response:
        status_code=200
        def json(self): return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(raw)}]}}],'usageMetadata':{'totalTokenCount':42}}
    def post(*a,**kw): calls.append(kw);return Response()
    result=extract_live_v3(reports,'test',post=post);assert len(calls)==1 and len(result['findings'])==5
    p=tmp_path/'result.json';save_result(p,result);assert load_cached_v3(p,reports)['mode']=='cached_gemini'
    reports[0]['sha256']='changed'
    with pytest.raises(ValueError):load_cached_v3(p,reports)


def test_overload_no_retry():
    reports,_=fixture();calls=[]
    class Response: status_code=503
    def post(*a,**kw): calls.append(1);return Response()
    with pytest.raises(ExtractionError,match='503'):extract_live_v3(reports,'test',post=post)
    assert len(calls)==1
