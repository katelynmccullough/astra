from math import isfinite


AIRCRAFT_PROFILE = {
    "name": "Jetson ONE",
    "advertised_endurance_min": 20,
    "advertised_max_speed_kmh": 102,
    "occupants": 1,
    "source": "https://jetson.com/jetson-one",
    "validated": False
}


def modeled_radius(
    endurance_min,
    speed_kmh,
    reserve_pct,
    assessment_min
):
    """
    Simplified theoretical coverage model.

    Not a validated aircraft performance model.
    Not intended for operational flight planning.
    """

    values = (
        endurance_min,
        speed_kmh,
        reserve_pct,
        assessment_min
    )

    if not all(isfinite(v) for v in values):
        raise ValueError("Invalid numeric input.")

    if (
        endurance_min < 0
        or speed_kmh < 0
        or not 0 <= reserve_pct <= 100
        or assessment_min < 0
    ):
        raise ValueError("Invalid model assumptions.")

    usable_minutes = endurance_min * (
        1 - reserve_pct / 100
    )

    travel_minutes = max(
        0,
        usable_minutes - assessment_min
    )

    radius = (
        speed_kmh * travel_minutes / 120
    )

    return radius