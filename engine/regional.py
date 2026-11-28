"""County-scale research model. Not a flight or dispatch planner."""
from random import Random
from math import isfinite
import pandas as pd
from engine.optimizer import optimize, rank_launch_sites

FACTORS = (0.6, 0.8, 1.0)


def load_census(path):
    df = pd.read_csv(path, dtype={'geoid': str})
    required = {'geoid', 'name', 'population', 'lat', 'lon'}
    if not required <= set(df.columns):
        raise ValueError('Census file is missing required columns.')
    if df.empty or df['geoid'].duplicated().any() or df['geoid'].isna().any():
        raise ValueError('Empty dataset or invalid/duplicate GEOIDs.')
    if not df['geoid'].str.fullmatch(r'12105\d{6}').all():
        raise ValueError('Expected Polk County census tract GEOIDs.')
    for col in ('population', 'lat', 'lon'):
        df[col] = pd.to_numeric(df[col], errors='raise')
        if not df[col].map(isfinite).all():
            raise ValueError(f'Nonfinite values in {col}.')
    if (df['population'] < 0).any() or (df['population'] % 1 != 0).any():
        raise ValueError('Population must be nonnegative integers.')
    if not df['lat'].between(-90, 90).all() or not df['lon'].between(-180, 180).all():
        raise ValueError('Invalid coordinates.')
    df['population'] = df['population'].astype(int)
    if df['population'].sum() <= 0:
        raise ValueError('Total population must be positive.')
    return df.sort_values('geoid').reset_index(drop=True)


def build_tasks(df, blocked_pct, seed):
    """Select a reproducible fraction of tracts as inaccessible by ground.

    Population is a proxy weight, not an emergency demand estimate.
    """
    if not 0 <= blocked_pct <= 100:
        raise ValueError('Disruption percentage must be between 0 and 100.')
    records = df.sort_values('geoid').to_dict('records')
    order = list(range(len(records)))
    Random(seed).shuffle(order)
    blocked = set(order[:round(len(records) * blocked_pct / 100)])
    return [dict(geoid=r['geoid'], name=r['name'], weight=int(r['population']),
                 lat=float(r['lat']), lon=float(r['lon']), ground=i not in blocked)
            for i, r in enumerate(records)]


def evaluate_region(tasks, ground_slots, air_slots, radius_km):
    """Compare abstract sample origins under three coverage assumptions.

    All air slots share a single abstract origin; allocation may adapt by
    scenario. Representative Census points are not verified launch sites.
    """
    baseline = optimize(tasks, ground_slots, 0, set())
    total = sum(t['weight'] for t in tasks)
    if not tasks or not total or air_slots <= 0 or radius_km <= 0:
        return baseline, [], []
    sites = [(t['lat'], t['lon']) for t in tasks]
    scenarios = [rank_launch_sites(tasks, sites, ground_slots, air_slots,
                                   radius_km * f) for f in FACTORS]
    indexed = [{r['site']: r for r in rows} for rows in scenarios]
    nominal = []
    for row in scenarios[-1]:
        scores = [idx[row['site']]['coverage'] for idx in indexed]
        nominal.append({**row, 'scores': scores, 'worst': min(scores),
                        'average': sum(scores) / len(scores)})
    robust = sorted(nominal, key=lambda r: (-r['worst'], -r['average'], -r['coverage']))
    return baseline, nominal, robust
