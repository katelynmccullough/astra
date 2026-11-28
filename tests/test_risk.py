import pandas as pd
import pytest
from engine.risk import load_integrated, priority_shares, build_weighted_tasks, common_metrics, PRESETS
from engine.optimizer import optimize


def fixture():
    return pd.DataFrame([dict(geoid=f'12105{i:06d}', name=f'Tract {i}', population=p, lat=28+i*.01, lon=-81.7, hurricane_loss_score=h, flood_loss_score=f, social_vulnerability=v, fema_match_status='both') for i,(p,h,f,v) in enumerate([(900,10,20,10),(100,90,80,90)])])


def test_normalized_priorities_and_common_metrics():
    df=fixture()
    assert priority_shares(df, PRESETS['Population-first']).tolist()==[.9,.1]
    assert sum(priority_shares(df, PRESETS['Balanced disaster risk']))==pytest.approx(1)
    a=build_weighted_tasks(df,0,42,PRESETS['Population-first'])
    b=build_weighted_tasks(df,0,42,PRESETS['Vulnerability-first'])
    assert [t['ground'] for t in a]==[t['ground'] for t in b]
    ra=optimize(a,1,0,set()); rb=optimize(b,1,0,set())
    assert ra[1]==(0,) and rb[1]==(1,)
    assert common_metrics(a,ra)['population']==90
    assert common_metrics(b,rb)['social_vulnerability']==90


def test_reject_invalid_weights_and_data():
    df=fixture()
    for w in [(0,0,0,0),(-1,1,1,1),(float('nan'),1,1,1)]:
        with pytest.raises(ValueError): priority_shares(df,w)
    df.loc[0,'social_vulnerability']=None
    with pytest.raises(ValueError): priority_shares(df,PRESETS['Vulnerability-first'])


def test_integrated_validation(tmp_path):
    df=fixture(); census=tmp_path/'census.csv'; integrated=tmp_path/'integrated.csv'
    df[['geoid','name','population','lat','lon']].to_csv(census,index=False)
    df.to_csv(integrated,index=False)
    assert len(load_integrated(integrated,census))==2
    df.loc[0,'fema_match_status']='left_only'; df.to_csv(integrated,index=False)
    with pytest.raises(ValueError): load_integrated(integrated,census)
