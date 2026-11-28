
from engine.optimizer import optimize, distance_km


COVERAGE_SCENARIOS = {
    "Reduced": 0.60,
    "Moderate": 0.80,
    "Nominal": 1.00
}


def rank_robust_sites(
    tasks,
    sites,
    ground_slots,
    air_slots,
    radius_km
):

    total_need = sum(
        task["weight"] for task in tasks
    )

    rankings = []

    for i, (lat, lon) in enumerate(sites, 1):

        scores = []
        nominal_eligible = set()

        for factor in COVERAGE_SCENARIOS.values():

            radius = radius_km * factor

            eligible = {
                j for j, task in enumerate(tasks)
                if radius > 0 and distance_km(
                    lat,
                    lon,
                    task["lat"],
                    task["lon"]
                ) <= radius
            }

            score, _, _ = optimize(
                tasks,
                ground_slots,
                air_slots,
                eligible
            )

            coverage = (
                100 * score / total_need
                if total_need else 0
            )

            scores.append(coverage)

            nominal_eligible = eligible

        rankings.append({
            "site": f"Site {i}",
            "scores": scores,
            "worst": min(scores),
            "average": sum(scores) / len(scores),
            "nominal": scores[-1],
            "eligible": nominal_eligible
        })

    return sorted(
        rankings,
        key=lambda row: (
            -row["worst"],
            -row["average"],
            -row["nominal"]
        )
    )
