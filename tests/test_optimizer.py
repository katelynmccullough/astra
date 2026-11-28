from itertools import product
from random import Random
from engine.optimizer import optimize, generate_candidate_grid, rank_launch_sites


def brute_force(tasks, ground_slots, air_slots, eligible):
    best = 0
    for choices in product(range(3), repeat=len(tasks)):
        ground = [i for i, c in enumerate(choices) if c == 1]
        air = [i for i, c in enumerate(choices) if c == 2]
        if len(ground) > ground_slots or len(air) > air_slots:
            continue
        if any(not tasks[i]['ground'] for i in ground):
            continue
        if any(i not in eligible for i in air):
            continue
        best = max(best, sum(tasks[i]['weight'] for i in ground + air))
    return best


def test_matches_exhaustive_search():
    rng = Random(42)
    for _ in range(500):
        n = rng.randint(0, 7)
        tasks = [{'weight': rng.randint(0, 20), 'ground': rng.choice([True, False])} for _ in range(n)]
        eligible = {i for i in range(n) if rng.choice([True, False])}
        g, a = rng.randint(0, 4), rng.randint(0, 4)
        score, ground, air = optimize(tasks, g, a, eligible)
        assert score == brute_force(tasks, g, a, eligible)
        assert len(ground) <= g and len(air) <= a
        assert not set(ground) & set(air)
        assert all(tasks[i]['ground'] for i in ground)
        assert set(air) <= eligible
        assert score == sum(tasks[i]['weight'] for i in (*ground, *air))


def test_original_hurricane_scenario():
    tasks = [
        {'lat': 28.04, 'lon': -81.73, 'weight': 9, 'ground': True},
        {'lat': 28.07, 'lon': -81.69, 'weight': 8, 'ground': False},
        {'lat': 28.10, 'lon': -81.75, 'weight': 6, 'ground': False},
        {'lat': 28.02, 'lon': -81.68, 'weight': 5, 'ground': True},
        {'lat': 28.08, 'lon': -81.77, 'weight': 7, 'ground': True},
    ]
    grid = generate_candidate_grid(tasks)
    rankings = rank_launch_sites(tasks, grid, 2, 1, 4)
    assert len(grid) == 121
    assert abs(rankings[0]['coverage'] - 100 * 24 / 35) < 1e-9
    assert sum(row['coverage'] == rankings[0]['coverage'] for row in rankings) == 47
    assert optimize(tasks, 2, 0, set())[0] == 16
    assert all(row['coverage'] == 100 * 16 / 35 for row in rank_launch_sites(tasks, grid, 2, 1, 0))


def test_county_scale_synthetic():
    rng = Random(10)
    tasks = [{'lat': 27.7 + rng.random() * .6, 'lon': -82 + rng.random() * .6,
              'weight': rng.randint(1000, 8000), 'ground': rng.random() > .3} for _ in range(174)]
    grid = generate_candidate_grid(tasks)
    baseline = optimize(tasks, 10, 0, set())[0]
    rankings = rank_launch_sites(tasks, grid, 10, 10, 4)
    assert len(rankings) == 121
    assert all(row['coverage'] >= 100 * baseline / sum(t['weight'] for t in tasks) for row in rankings)
