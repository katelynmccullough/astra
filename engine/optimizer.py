from math import radians, sin, cos, asin, sqrt, isfinite


def distance_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 6371 * 2 * asin(sqrt(max(0, min(1, a))))


def optimize(tasks, ground_slots, air_slots, eligible):
    """Exact maximum-weight allocation for nonnegative task weights.

    Each task uses at most one resource slot. Each slot covers at most
    one task. All slots of a given type are interchangeable.
    """
    if not isinstance(ground_slots, int) or not isinstance(air_slots, int):
        raise ValueError('Resource counts must be integers.')
    if min(ground_slots, air_slots) < 0:
        raise ValueError('Resource counts cannot be negative.')
    weights = [task['weight'] for task in tasks]
    if any(not isfinite(w) or w < 0 for w in weights):
        raise ValueError('Weights must be finite and nonnegative.')
    eligible = set(eligible)
    if any(not isinstance(i, int) or not 0 <= i < len(tasks) for i in eligible):
        raise ValueError('Invalid eligible task index.')

    ground_only, air_only, shared = [], [], []
    for i, task in enumerate(tasks):
        if task['ground'] and i in eligible:
            shared.append(i)
        elif task['ground']:
            ground_only.append(i)
        elif i in eligible:
            air_only.append(i)

    for group in (ground_only, air_only, shared):
        group.sort(key=lambda i: (-weights[i], i))

    def prefix(group):
        sums = [0]
        for i in group:
            sums.append(sums[-1] + weights[i])
        return sums

    gp, ap, sp = map(prefix, (ground_only, air_only, shared))
    best_score = -1
    best_counts = (0, 0, 0, 0)
    for g_shared in range(min(ground_slots, len(shared)) + 1):
        for a_shared in range(min(air_slots, len(shared) - g_shared) + 1):
            g_only = min(ground_slots - g_shared, len(ground_only))
            a_only = min(air_slots - a_shared, len(air_only))
            score = gp[g_only] + ap[a_only] + sp[g_shared + a_shared]
            if score > best_score:
                best_score = score
                best_counts = (g_shared, a_shared, g_only, a_only)

    gs, aas, go, ao = best_counts
    ground = tuple(ground_only[:go] + shared[:gs])
    air = tuple(air_only[:ao] + shared[gs:gs + aas])
    return best_score, ground, air


def rank_launch_sites(tasks, sites, ground_slots, air_slots, radius_km):
    total_need = sum(task['weight'] for task in tasks)
    rankings = []
    for i, (lat, lon) in enumerate(sites, 1):
        eligible = {
            j for j, task in enumerate(tasks)
            if radius_km > 0 and distance_km(lat, lon, task['lat'], task['lon']) <= radius_km
        }
        score, _, _ = optimize(tasks, ground_slots, air_slots, eligible)
        rankings.append({
            'site': f'Site {i}',
            'latitude': lat,
            'longitude': lon,
            'coverage': 100 * score / total_need if total_need else 0,
            'eligible': eligible,
        })
    return sorted(rankings, key=lambda row: -row['coverage'])


def generate_candidate_grid(tasks, resolution=11):
    if not tasks:
        return []
    if not isinstance(resolution, int) or resolution < 2:
        raise ValueError('Resolution must be an integer of at least 2.')
    min_lat = min(task['lat'] for task in tasks)
    max_lat = max(task['lat'] for task in tasks)
    min_lon = min(task['lon'] for task in tasks)
    max_lon = max(task['lon'] for task in tasks)
    return [
        (min_lat + (max_lat - min_lat) * i / (resolution - 1),
         min_lon + (max_lon - min_lon) * j / (resolution - 1))
        for i in range(resolution) for j in range(resolution)
    ]
