import pandas as pd
from random import Random
from engine.regional import load_census, build_tasks, evaluate_region


def sample(n=174):
    rng=Random(12)
    return pd.DataFrame([dict(geoid=f'12105{i:06d}', name=f'Tract {i}', population=rng.randrange(1000,8000),lat=27.7+rng.random()*.6,lon=-82+rng.random()*.6) for i in range(n)])


def test_data_and_reproducibility(tmp_path):
    p=tmp_path/'test.csv'
    sample().to_csv(p,index=False)
    df=load_census(p)
    a=build_tasks(df,35,42)
    b=build_tasks(df,35,42)
    assert a==b and len(a)==174
    assert sum(not t['ground'] for t in a)==61
    assert sum(t['weight'] for t in a)==df.population.sum()


def test_regional_robust_and_gate():
    tasks=build_tasks(sample(),35,42)
    base,nominal,robust=evaluate_region(tasks,2,1,4)
    assert len(nominal)==len(robust)==174
    assert robust[0]['worst']>=nominal[0]['worst']
    assert all(r['scores']==sorted(r['scores']) for r in nominal)
    assert all(r['worst'] >= 100*base[0]/sum(t['weight'] for t in tasks)-1e-9 for r in nominal)
    assert evaluate_region(tasks,2,0,4)==(base,[],[])
    assert evaluate_region(tasks,2,1,0)==(base,[],[])
