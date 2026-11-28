"""Transparent tract-level planning priorities; not actual emergency demand."""
from pathlib import Path
import pandas as pd
import numpy as np
from engine.regional import load_census, build_tasks

FACTORS = ('population', 'hurricane_loss_score', 'flood_loss_score', 'social_vulnerability')
PRESETS = {
    'Population-first': (100, 0, 0, 0),
    'Balanced disaster risk': (40, 30, 20, 10),
    'Vulnerability-first': (20, 20, 20, 40),
}


def load_integrated(path, census_path):
    df = load_census(path)
    census = load_census(census_path)
    cols = ['geoid', 'population', 'lat', 'lon']
    if not df[cols].equals(census[cols]):
        raise ValueError('Integrated data do not match the Census snapshot.')
    missing = set(FACTORS) - set(df.columns)
    if missing:
        raise ValueError(f'Missing risk fields: {sorted(missing)}')
    if 'fema_match_status' not in df or not df['fema_match_status'].eq('both').all():
        raise ValueError('FEMA join is incomplete.')
    for col in FACTORS[1:]:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        if not df[col].between(0, 100).all():
            raise ValueError(f'Missing or invalid FEMA values in {col}.')
    return df


def priority_shares(df, weights):
    """Blend normalized county-wide factor shares, avoiding scale mismatch."""
    w = np.asarray(weights, dtype=float)
    if w.shape != (4,) or not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0:
        raise ValueError('Choose four nonnegative weights with a positive sum.')
    w = w / w.sum()
    shares = np.zeros(len(df), dtype=float)
    for col, alpha in zip(FACTORS, w):
        if alpha == 0:
            continue
        x = pd.to_numeric(df[col], errors='coerce').to_numpy(dtype=float)
        if not np.isfinite(x).all() or (x < 0).any() or x.sum() <= 0:
            raise ValueError(f'Invalid or zero-total factor: {col}.')
        shares += alpha * x / x.sum()
    return shares


def build_weighted_tasks(df, blocked_pct, seed, weights):
    df = df.sort_values('geoid').reset_index(drop=True)
    tasks = build_tasks(df, blocked_pct, seed)
    shares = priority_shares(df, weights)
    for task, (_, row), share in zip(tasks, df.iterrows(), shares):
        task['population'] = int(row['population'])
        for col in FACTORS[1:]:
            task[col] = float(row[col])
        # Integer objective units keep the existing exact solver deterministic.
        task['weight'] = int(round(share * 1_000_000))
    return tasks


def common_metrics(tasks, result):
    """Evaluate any strategy using the same factor denominators."""
    chosen = set(result[1]) | set(result[2])
    metrics = {}
    for col in FACTORS:
        total = sum(t[col] for t in tasks)
        metrics[col] = 100 * sum(tasks[i][col] for i in chosen) / total if total else None
    return metrics
