from engine.recon import review_candidates, plan_recon, RULES

def fixture():
    # Simulated extraction records shaped like the validated V3 cache.
    findings=[]
    for i,r in enumerate(RULES):
        if r['id']=='R3': continue
        findings.append(dict(id=f'F{i}',source_id=r['source'],passage_id=r['passage'],hazard=r['hazard'],location=r['location'],observation='Historical observation',evidence=' '.join(r['terms']),source_url='https://example.org',source_date='2024-10-17'))
    return {'findings':findings}

def test_review_mapping_and_missing_evidence():
    data=fixture(); rows=review_candidates(data)
    assert len(rows)==4 and rows[1]['finding_id']==rows[2]['finding_id']
    data['findings'][0]['evidence']='irrelevant'
    assert len(review_candidates(data))==3

def test_recon_constraints_and_robust_selection():
    rows=review_candidates(fixture()); p=plan_recon(rows,2,4,True)
    assert len(p['rows'])==3 and len(p['assigned'])<=2
    assert p['selected']['worst']>=p['nominal']['worst']
    assert all(r['counts']==sorted(r['counts']) for r in p['rows'])
    assert set(p['assigned'])<=set(r['id'] for r in rows)
    assert plan_recon(rows,2,4,False)['assigned']==[]
    assert plan_recon(rows,0,4,True)['assigned']==[]
    assert plan_recon([],2,4,True)['selected'] is None
