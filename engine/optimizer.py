from itertools import combinations
from math import radians, sin, cos, asin, sqrt


# --------------------------------
# GEOGRAPHIC DISTANCE
# --------------------------------

def distance_km(lat1, lon1, lat2, lon2):

    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin(dlon / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(min(1, a)))


# --------------------------------
# RESOURCE ALLOCATION OPTIMIZER
# --------------------------------

def optimize(tasks, ground_slots, air_slots, eligible):

    ground = [
        i for i, task in enumerate(tasks)
        if task["ground"]
    ]

    best = (-1, (), ())

    for g in combinations(
        ground, min(ground_slots, len(ground))
    ):

        remaining = sorted(
            set(eligible) - set(g),
            key=lambda i: (-tasks[i]["weight"], i)
        )

        a = tuple(remaining[:air_slots])

        score = sum(
            tasks[i]["weight"] for i in (*g, *a)
        )

        if score > best[0]:
            best = (score, g, a)

    return best


# --------------------------------
# LAUNCH SITE OPTIMIZER
# --------------------------------

def rank_launch_sites(
    tasks, sites, ground_slots,
    air_slots, radius_km
):

    total_need = sum(
        task["weight"] for task in tasks
    )

    rankings = []

    for i, (lat, lon) in enumerate(sites, 1):

        eligible = {
            j for j, task in enumerate(tasks)
            if distance_km(
                lat, lon,
                task["lat"], task["lon"]
            ) <= radius_km
        }

        score, _, _ = optimize(
            tasks,
            ground_slots,
            air_slots,
            eligible
        )

        rankings.append({
            "site": f"Site {i}",
            "latitude": lat,
            "longitude": lon,
            "coverage": (
                100 * score / total_need
                if total_need else 0
            ),
            "eligible": eligible
        })

    return sorted(
        rankings,
        key=lambda row: -row["coverage"]
    )

# --------------------------------
# AUTOMATIC SPATIAL OPTIMIZATION
# --------------------------------

def generate_candidate_grid(tasks, resolution=11):

    min_lat = min(task["lat"] for task in tasks)
    max_lat = max(task["lat"] for task in tasks)

    min_lon = min(task["lon"] for task in tasks)
    max_lon = max(task["lon"] for task in tasks)

    candidates = []

    for i in range(resolution):

        lat = min_lat + (
            (max_lat - min_lat)
            * i / (resolution - 1)
        )

        for j in range(resolution):

            lon = min_lon + (
                (max_lon - min_lon)
                * j / (resolution - 1)
            )

            candidates.append((lat, lon))

    return candidates